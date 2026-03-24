from agents_apis.common_dto import StatusMessageData
from agents_apis.code_executor.code_executor_dto import CodeExecutorRequestDTO
from agents_apis.code_executor.code_interpreter_plugin.code_executor_plugin import (
    execute_code,
)


class CodeExecutorService:

    async def process(
        self,
        request_obj: CodeExecutorRequestDTO,
        status_message: StatusMessageData,
        rest_id: str,
        logger,
        use_amqp_over_websockets: bool = False,
    ):
        await execute_code(
            rest_id,
            logger,
            request_obj.code,
            endpoint=request_obj.container_app_session_pool_endpoint,
            status_message=status_message,
            send_status_update=request_obj.send_status_update,
            use_amqp_over_websockets=use_amqp_over_websockets,
            namespace=request_obj.service_bus_config.fully_qualified_namespace,
            topic_name=request_obj.service_bus_config.topic_name,
            status_message_application_properties=request_obj.status_message_application_properties,
        )
