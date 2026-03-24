

# @ray.remote
# class AzureServiceBusTopicSender:
#     def __init__(
#             self, 
#             fully_qualified_namespace: str, 
#             topic_name: str,
#             credential: DefaultAzureCredential
#         ):
#         self.credential = credential
#         self.client = ServiceBusClient(
#             fully_qualified_namespace, 
#             self.credential
#             )
#         self.sender = self.client.get_topic_sender(
#             topic_name
#             )
        
#     def send(self, message: object) -> None:
#         self.sender.send_messages(ServiceBusMessage(json.dumps(message)))


# @ray.remote
# class AzureServiceBusTopic:
#     def __init__(self, config: AzureServiceBusConfig):
#         self.credential = DefaultAzureCredential()
#         self.config: AzureServiceBusConfig = config
    
#     async def get_sender(
#             self
#             ) -> ActorHandle:
#         return AzureServiceBusTopicSender.remote(
#             self.config.fully_qualified_namespace, 
#             self.config.topic_name
#             )

#     async def send_message(
#         self,
#         message: object
#     ) -> None:
#         with ServiceBusClient(
#             self.config.fully_qualified_namespace, 
#             self.credential
#         ) as client:
#             with client.get_topic_sender(self.config.topic_name) as sender:
#                 sender.send_messages(ServiceBusMessage(json.dumps(message)))


# @ray.remote
# class AzureServiceBusNamespace:
#     def __init__(self, fully_qualified_namespace: str):
#         self.fqn = fully_qualified_namespace


# @ray.remote
# class AzureServiceBus:
#     def __init__(self):
#         self.namespaces: dict[
#             str,
#             tuple[
#                 Union[
#                     ActorHandle, 
#                     AzureServiceBusNamespace
#                 ],
#                 datetime
#             ]
#         ] = {}
    
#     def __getitem__(self, key: str) -> Union[
#         ActorHandle, 
#         AzureServiceBusNamespace
#     ]:
#         if key in self.namespaces:
#             time_now = datetime.now()
#             self.namespaces[key] = (AzureServiceBusNamespace(key), time_now)
#         return self.namespaces[key]