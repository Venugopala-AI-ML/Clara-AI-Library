import json
import os

from azure.identity import DefaultAzureCredential
from azure.servicebus import ServiceBusClient, ServiceBusMessage, TransportType

from agents_apis.common_dto import (
    StatusMessageData,
)


def send_message_to_service_bus(
    rest_id: str,
    topic_name: str,
    message: StatusMessageData,
    fully_qualified_namespace: str,
    application_properties: dict = {},
    use_amqp_over_websockets: bool = False,
) -> None:
    """
    Sends a message to an Azure Service Bus topic.
    This function supports both connection string authentication and managed identity
    authentication for connecting to the Azure Service Bus. It also allows the use of
    AMQP over WebSockets if specified.
    Args:
        topic_name (str): The name of the Service Bus topic to send the message to.
        message (StatusMessageData): The message to send, represented as an instance of
            `StatusMessageData`. The message will be serialized to JSON format.
        fully_qualified_namespace (str): The fully qualified namespace of the Service Bus,
            or a connection string if using connection string authentication.
        application_properties (dict, optional): A dictionary of application-specific
            properties to include with the message. Defaults to None.
        use_amqp_over_websockets (bool, optional): Whether to use AMQP over WebSockets
            for communication. Defaults to False.
    Returns:
        None
    Raises:
        Any exceptions raised by the Azure Service Bus SDK during message sending.
    Notes:
        - If `fully_qualified_namespace` starts with "Endpoint=", it is treated as a
          connection string for authentication.
        - If `fully_qualified_namespace` does not start with "Endpoint=", managed identity
          authentication is used.
        - The `timeout` for sending the message is set to 10 seconds.
    """
    transport_type = (
        TransportType.AmqpOverWebsocket
        if use_amqp_over_websockets
        else TransportType.Amqp
    )

    if fully_qualified_namespace.startswith("Endpoint="):
        # Use connection string authentication
        servicebus_client = ServiceBusClient.from_connection_string(
            conn_str=fully_qualified_namespace,
            transport_type=transport_type,
        )
    else:
        # Use managed identity authentication
        servicebus_client = ServiceBusClient(
            fully_qualified_namespace=fully_qualified_namespace,
            credential=DefaultAzureCredential(),
            transport_type=transport_type,
        )

    with servicebus_client:
        sender = servicebus_client.get_topic_sender(topic_name=topic_name)
        service_bus_message = ServiceBusMessage(
            json.dumps(message.__dict__),
            application_properties=application_properties or None,
            session_id=rest_id,
        )

        # Remove this logic once Connection from Service Bus to VDI is fixed.
        environment = os.environ.get("ENVIRONMENT", "local")
        if environment != "local":
            sender.send_messages(service_bus_message, timeout=10)
        else:
            try:
                sender.send_messages(service_bus_message, timeout=10)
                # print(message.__dict__)
            except Exception as exec:
                print(message.__dict__)


def get_messages_from_service_bus(
    topic_name: str,
    subscription_name: str,
    fully_qualified_namespace: str,
    message_count: int,
    rest_id: str = None,
    use_amqp_over_websockets: bool = False,
    max_wait_time: int = 10,
) -> list:
    """
    Retrieves message bodies from an Azure Service Bus subscription and returns them as a list of dictionaries.
    If rest_id is provided, only messages matching that rest_id are returned. If rest_id is None, all messages are returned.
    Args:
        topic_name (str): The name of the Service Bus topic to read messages from.
        subscription_name (str): The name of the subscription to read messages from.
        fully_qualified_namespace (str): The fully qualified namespace of the Service Bus,
            or a connection string if using connection string authentication.
        message_count (int): The number of messages to retrieve.
        rest_id (str, optional): The rest_id to filter messages by. If None, retrieves all messages.
        use_amqp_over_websockets (bool, optional): Whether to use AMQP over WebSockets
            for communication. Defaults to False.
        max_wait_time (int, optional): The maximum time to wait for messages. Defaults to 10 seconds.
    Returns:
        list: A list of dictionaries representing the message bodies retrieved from the subscription.
    Raises:
        Any exceptions raised by the Azure Service Bus SDK during message reading.
    """
    transport_type = (
        TransportType.AmqpOverWebsocket
        if use_amqp_over_websockets
        else TransportType.Amqp
    )

    if fully_qualified_namespace.startswith("Endpoint="):
        servicebus_client = ServiceBusClient.from_connection_string(
            conn_str=fully_qualified_namespace,
            transport_type=transport_type,
        )
    else:
        servicebus_client = ServiceBusClient(
            fully_qualified_namespace=fully_qualified_namespace,
            credential=DefaultAzureCredential(),
            transport_type=transport_type,
        )

    messages_list = []

    with servicebus_client:
        receiver = servicebus_client.get_subscription_receiver(
            topic_name=topic_name, subscription_name=subscription_name
        )

        with receiver:
            while len(messages_list) < message_count:
                received_messages = receiver.receive_messages(
                    max_wait_time=max_wait_time
                )
                if not received_messages:
                    break
                for message in received_messages:
                    try:
                        msg_body = json.loads(str(message))
                        if rest_id is None or msg_body.get("rest_id") == rest_id:
                            messages_list.append(msg_body)
                            receiver.complete_message(message)
                            if len(messages_list) >= message_count:
                                break
                        else:
                            receiver.abandon_message(message)
                    except Exception:
                        receiver.abandon_message(message)
                if len(messages_list) >= message_count:
                    break
    return messages_list