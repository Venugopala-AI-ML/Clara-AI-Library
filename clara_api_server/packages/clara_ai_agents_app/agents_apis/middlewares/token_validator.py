import json
import time
from dataclasses import dataclass
from typing import List, Optional

import aiohttp
import jwt
from jwt.exceptions import ExpiredSignatureError, InvalidSignatureError

from agents_apis.utilities.custom_exceptions import (
    AuthenticationException,
)

# Constants for JWT claims
USER_ID_TOKEN_KEY = "preferred_username"
OBJECT_ID_KEY = "oid"
USER_NAME_KEY = "name"
GROUPS_TOKEN_KEY = "groups"


@dataclass
class IdentityInfo:
    """Represents identity or principal claims extracted from a validated token.

    Attributes:
        principal_id (str): The ID of the subject (user or service principal).
        is_service_principal (bool): Indicates if this identity is a service principal (True) or a user (False).
        display_name (Optional[str]): The display name (if it's a user), None otherwise.
        group_ids (Optional[list[str]]): The group IDs or names the principal belongs to, if any.

    """
    principal_id: str
    is_service_principal: bool
    username: Optional[str] = None
    display_name: Optional[str] = None
    group_ids: Optional[List[str]] = None

async def _async_get_json_http_response(url, **kwargs):
    async with aiohttp.ClientSession(trust_env=True) as session:
        async with session.get(url, **kwargs) as response:
            res_status = response.status
            res_text = await response.text()
    try:
        return json.loads(res_text)
    except Exception as e:
        raise ValueError(
            f"{type(e)}: {str(e)} | Response status: {res_status} | Response: {res_text}"
        )


class TokenValidator:
    """Validates Azure AD-issued JWT access tokens against a given audience and tenant.

    This class fetches the necessary JWKS (public keys) from the well-known OpenID
    configuration endpoint to validate the token signature. It caches these keys
    for a specified period (default: 86400 seconds / 1 day).

    Attributes:
        audience (str): The expected audience (aud) claim in the token.
        tenant_id (str): Azure Active Directory tenant ID.
        authority (str): Base authority URL (e.g., https://login.microsoftonline.com/{tenant_id}).
        cache_period (int): The duration in seconds for which the JWKS will be cached.

    """

    def __init__(
        self,
        audience: str,
        tenant_id: str,
        authority: str,
        cache_period: int = 86400,
    ):
        """Initializes the TokenValidator with the necessary parameters.

        Args:
            audience (str): The expected audience (aud) claim in the token.
            tenant_id (str): Azure AD tenant ID.
            authority (str): Base authority URL (e.g., 'https://login.microsoftonline.com/<tenant_id>').s
            cache_period (int, optional): Time (in seconds) to cache the JWKS keys. Defaults to 86400 (1 day).

        """
        # Construct the issuer URIs
        self.__id_token_issuer_uri = f"{authority}/v2.0"
        self.__endpoints_uri = (
            f"{self.__id_token_issuer_uri}/.well-known/openid-configuration"
        )
        self.__access_token_issuer_uri = (
            f"https://sts.windows.net/{tenant_id}/"
        )

        self.__audience = audience
        self.__cache_period = cache_period
        self.__key = {
            "value": None,
            "exp": 0,
        }  # Stores the current JWKS key and its expiry time

    async def __get_jwks(self) -> dict:
        """Fetches the current JWKS from the configured OpenID Connect metadata endpoint.

        Returns:
            dict: The JSON Web Key Set (JWKS) containing one or more public keys.

        """
        # Retrieve the well-known OpenID configuration to get the JWKS URI
        issuer_end_points = await _async_get_json_http_response(
            self.__endpoints_uri
        )
        jwks_uri = issuer_end_points["jwks_uri"]

        # Fetch the actual JWKS
        return await _async_get_json_http_response(jwks_uri)

    async def validate_access_token(self, token: str) -> IdentityInfo:
        """Validates a given JWT access token against the configured audience and tenant.

        The method:
        1. Checks for an existing cached key; if none or expired, fetches a fresh JWKS.
        2. Verifies the token signature using the RSA public key.
        3. Ensures the 'iss' and 'aud' claims match the expected values.
        4. Identifies whether the token is from a user or an app by checking specific claims.

        Args:
            token (str): The JWT access token.

        Returns:
            UserDetails: An object containing details about the token (user/app ID, groups, etc.).

        Raises:
            InvalidSignatureException: If the token's signature is invalid.
            TokenExpiryException: If the token has expired.
            InvalidIssuerException: If the 'iss' claim does not match the expected issuer.

        """
        if not token:
            raise AuthenticationException("No token provided")
        # Attempt the verification process up to two times in case the JWKS key is stale
        for i in range(2):
            # If there is no cached key or the cached key is expired, fetch JWKS again
            if self.__key["value"] is None or self.__key["exp"] < int(
                time.time()
            ):
                kid = jwt.get_unverified_header(token)[
                    "kid"
                ]  # Extract the key ID from the token header
                jwks = await self.__get_jwks()

                # Find the matching key in the JWKS set
                for jwk in jwks["keys"]:
                    if jwk["kid"] == kid:
                        self.__key["value"] = (
                            jwt.algorithms.RSAAlgorithm.from_jwk(jwk)
                        )
                        self.__key["exp"] = (
                            int(time.time()) + self.__cache_period
                        )
                        break

            try:
                # Decode and validate the token (signature + audience)
                decoded_jwt = jwt.decode(
                    token,
                    key=self.__key["value"],
                    audience=self.__audience,
                    algorithms=["RS256"],
                )
                # If we reach here, the token is successfully decoded, break out of the retry loop
                break

            except InvalidSignatureError as e:
                # If this is the second attempt, raise an exception
                if i == 1:
                    raise AuthenticationException(
                        f"Invalid signature | {type(e)}: {str(e)}"
                    )
                # Force a refresh of the key on the next attempt
                self.__key["exp"] = 0

            except ExpiredSignatureError as e:
                raise AuthenticationException(
                    f"Token expired | {type(e)}: {str(e)}"
                )

        # Verify the issuer claim
        if decoded_jwt["iss"] not in (
            self.__id_token_issuer_uri,
            self.__access_token_issuer_uri,
        ):
            raise AuthenticationException(
                f"Issuer of the token doesn't match"
            )

        # Determine if this is a user token or app token
        if USER_ID_TOKEN_KEY in decoded_jwt:
            # It's a user token
            return IdentityInfo(
                principal_id=decoded_jwt.get(OBJECT_ID_KEY),
                is_service_principal=False,
                username=decoded_jwt.get(USER_ID_TOKEN_KEY),
                display_name=decoded_jwt.get(USER_NAME_KEY),
                group_ids=decoded_jwt.get(GROUPS_TOKEN_KEY),
            )
        else:
            # It's an app token
            return IdentityInfo(
                principal_id=decoded_jwt.get(OBJECT_ID_KEY),
                is_service_principal=True,
                username=None,
                display_name=None,
                group_ids=decoded_jwt.get(GROUPS_TOKEN_KEY),
            )