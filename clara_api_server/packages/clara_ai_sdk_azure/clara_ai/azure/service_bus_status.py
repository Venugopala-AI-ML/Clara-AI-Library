import json

from azure.identity.aio import DefaultAzureCredential
from azure.servicebus import ServiceBusMessage
from azure.servicebus.aio import ServiceBusClient


class AsyncServiceBusSender:
    """A helper class to send messages to an Azure Service Bus Topic using an async workflow.
    Usage Example:

        sender = AsyncServiceBusSender(
            fully_qualified_namespace="example.servicebus.windows.net",
            topic_name="my-topic"
        )
        await sender.send_message(StatusUpdateDTO(...))
        await sender.close()
    """

    def __init__(
        self,
        fully_qualified_namespace: str,
        topic_name: str,
    ):
        self.fully_qualified_namespace = fully_qualified_namespace
        self.topic_name = topic_name

        # Initialize the credential and client right in the constructor
        self._credential = DefaultAzureCredential()
        self._client = ServiceBusClient(
            fully_qualified_namespace=self.fully_qualified_namespace,
            credential=self._credential,
            retry_total=0,
        )

    async def send_message(self, message: dict) -> None:
        """Send a StatusUpdateDTO message to the configured Service Bus Topic.
        """
        sender = self._client.get_topic_sender(self.topic_name)
        async with sender:
            sb_message = ServiceBusMessage(json.dumps(message))
            await sender.send_messages(sb_message)

    async def close(self) -> None:
        """Cleanly close the underlying ServiceBusClient and Azure credential.
        """
        if self._client:
            await self._client.close()
        if self._credential:
            await self._credential.close()
