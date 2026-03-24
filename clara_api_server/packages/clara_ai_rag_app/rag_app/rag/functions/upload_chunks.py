import pickle
from contextlib import AsyncExitStack
from dataclasses import asdict

from beartype.typing import List

from clara_ai.api_utils.custom_exceptions import ServiceBusSenderException
from clara_ai.api_utils.logging import get_named_logger
from clara_ai.azure.service_bus_status import AsyncServiceBusSender
from clara_ai.datamodels.document_types.chat_document import (
    SearchIndexFileContentChunkDocument,
)
from clara_ai.datamodels.requests.configs import BusTransportType
from clara_ai.datamodels.requests.dto import StatusUpdateDTO
from rag_app.configs.env_config import app_config
from rag_app.constants.app_constants import (
    RECOVERABLE_EXCEPTIONS,
)
from rag_app.rag.models.request_dto import (
    UploadChunksRequestDTO,
)
from rag_app.rag_engine.indexing.core.api_functions import (
    upload_embedded_chunks_to_index,
)
from rag_app.rag_engine.shared.core.api_functions import (
    pull_and_initialize_file_from_blob,
)
from rag_app.utilities.utils import exc_to_msg


async def upload_chunks(payload: UploadChunksRequestDTO, rest_id: str) -> None:
    import anyio

    logger, handler = get_named_logger(
        "RagService.upload_chunks",
        app_insights_connection_string=app_config.APPLICATIONINSIGHTS_CONNECTION_STRING,
        rest_id=rest_id,
    )

    current_task = anyio.get_current_task()
    logger.info(
        f"Starting ingestion task:\n"
        f"repr: {repr(current_task)}\n"
        f"parent task ID: {current_task.parent_id}\n"
        f"id: {current_task.id}\n"
        f"name: {current_task.name}\n"
    )
    async with AsyncExitStack() as exit_stack:
        sender: AsyncServiceBusSender | None = None
        if payload.send_status_update:
            use_amqp_over_websockets = (
                payload.service_bus_config.transport_type
                == BusTransportType.WEBSOCKET
            )
            sender = await exit_stack.enter_async_context(
                AsyncServiceBusSender(
                    fully_qualified_namespace=payload.service_bus_config.fully_qualified_namespace,
                    topic_name=payload.service_bus_config.topic_name,
                    use_amqp_over_websockets=use_amqp_over_websockets,
                )
            )
        try:
            status = StatusUpdateDTO(
                rest_id=rest_id,
                on_step=0,
                total_steps=2,
                data=payload.status_message_body_metadata,
            )
            if payload.send_status_update and sender:
                status.on_step += 1
                await sender.send_message(
                    message=asdict(status),
                    application_properties=payload.status_message_application_properties,
                    session_id=rest_id,
                )
            # print("Getting file from blob")
            file = await pull_and_initialize_file_from_blob(
                azure_blob_config=payload.blob_config,
            )
            # print("Got file from blob")
            if payload.send_status_update and sender:
                status.on_step += 1
                await sender.send_message(
                    message=asdict(status),
                    application_properties=payload.status_message_application_properties,
                    session_id=rest_id,
                )

            pickled_chunks: List[SearchIndexFileContentChunkDocument] = (
                pickle.loads(file.bytes)
            )

            if not pickled_chunks:
                raise ValueError("No chunks found in the file.")

            if not pickled_chunks[0].content_vector:
                raise ValueError("No vector embeddings found in the chunks.")

            vectorstore_dimensions = len(pickled_chunks[0].content_vector)
            custom_metadata = pickled_chunks[0].custom_filter_fields

            await upload_embedded_chunks_to_index(
                chunks=pickled_chunks,
                ai_search_config=payload.search_config,
                custom_metadata=custom_metadata,
                vectorstore_dimensions=vectorstore_dimensions,
            )
            # print("Uploaded embedded chunks to index")
            if payload.send_status_update and sender:
                status.on_step += 1
                status.is_completed = True
                await sender.send_message(
                    message=asdict(status),
                    application_properties=payload.status_message_application_properties,
                    session_id=rest_id,
                )
        except ServiceBusSenderException as e:
            logger.error(e.user_msg, exc_info=e)
            raise
        except ExceptionGroup as eg:
            for exc in eg.exceptions:
                logger.exception("Batch error: %s", exc, exc_info=exc)

            if payload.send_status_update and sender:
                status.is_error = True
                status.is_recoverable = any(
                    exc.__class__.__name__ in RECOVERABLE_EXCEPTIONS
                    for exc in eg.exceptions
                )
                status.error_message = "; ".join(
                    exc_to_msg(exc) for exc in eg.exceptions
                )
                await sender.send_message(
                    message=asdict(status),
                    application_properties=payload.status_message_application_properties,
                    session_id=rest_id,
                )
            raise
        except Exception as e:
            logger.error(
                "Upload chunks failed with an exception/error.", exc_info=e
            )
            if payload.send_status_update and sender:
                if e.__class__.__name__ in RECOVERABLE_EXCEPTIONS:
                    status.is_recoverable = True
                status.is_error = True
                status.error_message = exc_to_msg(e)
                await sender.send_message(
                    message=asdict(status),
                    application_properties=payload.status_message_application_properties,
                    session_id=rest_id,
                )
            raise
