from beartype.typing import List

from clara_ai.azure.service_bus_status import (
    AsyncServiceBusReceiver,
)
from clara_ai.datamodels.requests.configs import (
    BusTransportType,
)
from clara_ai.datamodels.requests.dto import StatusUpdateDTO
from rag_app.rag.models.request_dto import StatusUpdateRequestDTO


async def get_service_bus_message(
    payload: StatusUpdateRequestDTO,
) -> List[StatusUpdateDTO]:
    receiver = AsyncServiceBusReceiver(
        fully_qualified_namespace=payload.service_bus_config.fully_qualified_namespace,
        topic_name=payload.service_bus_config.topic_name,
        use_amqp_over_websockets=(
            True
            if payload.service_bus_config.transport_type
            == BusTransportType.WEBSOCKET
            else False
        ),
    )
    return await receiver.poll_status_messages(
        payload.subscription,
        payload.session_id,
        period_seconds=payload.period_seconds,
    )
