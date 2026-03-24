import base64

from semantic_kernel import Kernel
from semantic_kernel.connectors.ai.function_choice_behavior import (
    FunctionChoiceBehavior,
)
from semantic_kernel.connectors.ai.open_ai.prompt_execution_settings.azure_chat_prompt_execution_settings import (
    AzureChatPromptExecutionSettings,
)
from semantic_kernel.connectors.ai.open_ai.services.azure_chat_completion import (
    AzureChatCompletion,
)
from semantic_kernel.contents.chat_history import ChatHistory
from semantic_kernel.functions.kernel_arguments import KernelArguments

from agents_apis.code_interpreter_multifiles.code_interpreter_multifiles_dto import (
    CodeInterpreterRequestDTO_MF,
)
from agents_apis.code_interpreter_multifiles.code_interpreter_plugin.code_interpreter_plugin import (
    code_interpreter_plugin,
)
from agents_apis.code_interpreter_multifiles.code_interpreter_plugin.token_validation import (
    auth_callback_factory,
)
from agents_apis.common_dto import StatusMessageData
from agents_apis.communication.azure_service_bus_async import (
    send_message_to_service_bus,
)
from agents_apis.configs.env_config import CI_OPENAI_API_VERSION
from agents_apis.constants.constants import scope, service_id
from agents_apis.errors import AgentErrors


class CodeInterpreterService_MF:
    _request_map = {}

    def _create_session(
        self,
        rest_id: str,
        request_obj: CodeInterpreterRequestDTO_MF,
        status_message: StatusMessageData,
        use_amqp_over_websockets: bool = False,
    ):
        # initialize kernel
        kernel = Kernel()

        chat_service = AzureChatCompletion(
            deployment_name=request_obj.llm_config.model,
            api_key=request_obj.llm_config.api_key,
            endpoint=request_obj.llm_config.endpoint,
            api_version=CI_OPENAI_API_VERSION,
            service_id=service_id,
        )
        kernel.add_service(chat_service)
        auth_token = auth_callback_factory(scope)

        sessions_tool = code_interpreter_plugin(
            rest_id=rest_id,
            auth_callback=auth_token,
            request_id=request_obj.id,
            pool_management_endpoint=request_obj.container_app_session_pool_endpoint,
            account_url=request_obj.blob_config.endpoint,
            account_key=request_obj.blob_config.api_key,
            input_container=request_obj.blob_config.source_blob_container,
            output_container=request_obj.blob_config.output_blob_container,
            status_message=status_message,
            send_status_update=request_obj.send_status_update,
            namespace=request_obj.service_bus_config.fully_qualified_namespace,
            topic_name=request_obj.service_bus_config.topic_name,
            status_message_application_properties=request_obj.status_message_application_properties,
            use_amqp_over_websockets=use_amqp_over_websockets,
        )
        kernel.add_plugin(sessions_tool, "SessionsTool")

        chat_function = kernel.add_function(
            prompt="{{$chat_history}}{{$user_input}}",
            plugin_name="ChatBot",
            function_name="chat",
        )

        req_settings = AzureChatPromptExecutionSettings(
            service_id=service_id, tool_choice="auto"
        )
        req_settings.function_choice_behavior = FunctionChoiceBehavior.Auto(
            auto_invoke=True, filters={"excluded_plugins": ["ChatBot"]}
        )
        arguments = KernelArguments(settings=req_settings)
        history = ChatHistory(
            system_message=(
                base64.b64decode(
                    request_obj.prompt_config[0].system_msg
                ).decode("utf-8")
                if request_obj.prompt_config[0].prompt_name
                == "CODE_INTERPRETER"
                else None
            )
        )

        return {
            "kernel": kernel,
            "chat_function": chat_function,
            "arguments": arguments,
            "history": history,
            "input_files": [],
        }

    async def process(
        self,
        request_obj: CodeInterpreterRequestDTO_MF,
        status_message: StatusMessageData,
        rest_id: str,
        logger,
        use_amqp_over_websockets: bool = False,
    ):
        send_status_update: bool = request_obj.send_status_update
        namespace = request_obj.service_bus_config.fully_qualified_namespace
        topic_name = request_obj.service_bus_config.topic_name
        kernel_details = None

        logger.info("Create session [START]")
        status_message.on_step = 1
        try:
            # if request_obj.id in self._request_map:
            #     logger.info(f"Request ID: {request_obj.id}, already exists")
            #     kernel_details = self._request_map.get(request_obj.id)
            # else:
            #     logger.info(
            #         f"Request ID: {request_obj.id}, not exists, creating new one"
            #     )
            #     kernel_details = self._create_session(
            #         rest_id,
            #         request_obj,
            #         status_message,
            #         use_amqp_over_websockets,
            #     )
            #     self._request_map[request_obj.id] = kernel_details
            #     logger.info("Create session [END]")
            kernel_details = self._create_session(
                rest_id,
                request_obj,
                status_message,
                use_amqp_over_websockets,
            )
            self._request_map[request_obj.id] = kernel_details
            logger.info("Create session [END]")

            if send_status_update:
                send_message_to_service_bus(
                    rest_id,
                    topic_name,
                    status_message,
                    namespace,
                    request_obj.status_message_application_properties,
                    use_amqp_over_websockets,
                )
        except Exception as err:
            logger.error(
                f"Error while creating code interpreter sesssion. | {type(err)}: {str(err)}",
                exc_info=True,
            )
            status_message.is_error = True
            status_message.error_message = (
                AgentErrors.CREATE_SESSION_ERROR.name
            )
            if send_status_update:
                send_message_to_service_bus(
                    rest_id,
                    topic_name,
                    status_message,
                    namespace,
                    request_obj.status_message_application_properties,
                    use_amqp_over_websockets,
                )
            return

        kernel = kernel_details["kernel"]
        chat_function = kernel_details["chat_function"]
        arguments = kernel_details["arguments"]
        history = kernel_details["history"]

        arguments["chat_history"] = history

        source_blob = request_obj.blob_config.source_blob_path
        if isinstance(source_blob, list) and source_blob:
            input_files = "', '".join(source_blob)
        elif isinstance(source_blob, str) and source_blob:
            input_files = source_blob
        else:
            input_files = ""

        if input_files:
            arguments["user_input"] = (
                str(request_obj.message)
                + f". Please upload the input file '{input_files}'"
            )
        else:
            arguments["user_input"] = request_obj.message

        logger.info("Invoke code interpreter plugin [START]")
        try:
            answer = await kernel.invoke(
                function=chat_function,
                arguments=arguments,
            )
            # Add user and assistant messages to chat history
            history.add_user_message(request_obj.message)
            history.add_assistant_message(str(answer))
            logger.info("Invoke code interpreter plugin [END]")

            if "sandbox:/mnt/data/" in str(answer):
                answer = str(answer).replace("sandbox:/mnt/data/", "")
            logger.info(f"Answer: {answer}")

            if send_status_update and status_message.is_error == True:
                status_message.output_type = "TEXT"
                status_message.output = str(answer)
                send_message_to_service_bus(
                    rest_id,
                    topic_name,
                    status_message,
                    namespace,
                    request_obj.status_message_application_properties,
                    use_amqp_over_websockets,
                )
                return

            if not status_message.output or not status_message.on_step == 1.3:
                status_message.output_type = "TEXT"
                status_message.output = str(answer)

            status_message.on_step = 2
            if send_status_update:
                if not status_message.is_error:
                    status_message.is_completed = True
                send_message_to_service_bus(
                    rest_id,
                    topic_name,
                    status_message,
                    namespace,
                    request_obj.status_message_application_properties,
                    use_amqp_over_websockets,
                )
                logger.info(f"Status updated: {status_message}")

        except Exception as err:
            logger.error(
                f"Error while Invoking functions of code interpreter | {type(err)}: {str(err)}",
                exc_info=True,
            )
            status_message.is_error = True
            status_message.error_message = (
                AgentErrors.FUNCTION_INVOKE_ERROR.name
            )
            if send_status_update:
                send_message_to_service_bus(
                    rest_id,
                    topic_name,
                    status_message,
                    namespace,
                    request_obj.status_message_application_properties,
                    use_amqp_over_websockets,
                )
            return
