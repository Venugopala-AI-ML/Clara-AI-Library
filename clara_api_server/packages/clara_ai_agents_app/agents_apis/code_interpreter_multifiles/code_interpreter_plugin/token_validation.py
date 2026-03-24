import datetime
import os

from azure.core.credentials import AccessToken
from azure.core.exceptions import ClientAuthenticationError
from azure.identity import ClientSecretCredential as cs
from azure.identity import DefaultAzureCredential, ManagedIdentityCredential

from agents_apis.configs.env_config import (
    AZURE_CLIENT_ID,
    AZURE_CLIENT_SECRET,
    AZURE_TENANT_ID,
    ENVIRONMENT,
)
from agents_apis.constants.constants import ACA_TOKEN_ENDPOINT

USER_ASSIGNED_CLIENT_ID = os.getenv("USER_ASSIGNED_CLIENT_ID", "")


def auth_callback_factory(scope):

    async def auth_callback() -> str:
        """Auth callback for the SessionsPythonTool.\
        """
        auth_token: AccessToken = None

        current_utc_timestamp = int(
            datetime.datetime.now(datetime.timezone.utc).timestamp()
        )

        if ENVIRONMENT == "local":
            credential = cs(
                tenant_id=AZURE_TENANT_ID,
                client_id=AZURE_CLIENT_ID,
                client_secret=AZURE_CLIENT_SECRET,
            )
        else:
            credential = ManagedIdentityCredential(
                client_id=USER_ASSIGNED_CLIENT_ID
            )

            # credential = DefaultAzureCredential()

        if not auth_token or auth_token.expires_on < current_utc_timestamp:
            try:
                auth_token = credential.get_token(ACA_TOKEN_ENDPOINT)
            except ClientAuthenticationError as cae:
                err_messages = getattr(cae, "messages", [])

        return auth_token.token

    return auth_callback
