import json

import aiohttp
from starlette import status
from starlette.responses import JSONResponse, Response

from agents_apis.configs.logging_config import create_logger
from agents_apis.utilities.response_wrapper import ResponseDTO

logger = create_logger("utils")


async def async_get_json_http_response(url, **kwargs):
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


def log_exception_and_return_response(
    user_msg: str,
    error_obj: Exception | None,
    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
) -> Response:
    logger.error(f"{user_msg} | {type(error_obj)}: {str(error_obj)}", exc_info=True)

    return JSONResponse(
        status_code=status_code,
        content=vars(ResponseDTO(success=False, message=user_msg)),
    )
