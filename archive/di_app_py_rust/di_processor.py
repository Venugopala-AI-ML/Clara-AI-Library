import aiohttp
import time
from typing import cast
import asyncio

async def extract_essentials(api_endpoint: str, api_key: str, file: bytes):
    res = None
    async with aiohttp.ClientSession() as session:
        async with session.post(
            url=api_endpoint,
            headers={"Ocp-Apim-Subscription-Key": api_key},
            data=file,
        ) as response:
            if response.status >= 400:
                print(f"Response: {await response.text()}")
            response.raise_for_status()
            res = response
    if not res:
        raise ValueError("No reponse from DI")
    print("Polling DI result...")
    timeout_seconds = 120
    polling_interval_seconds = 1

    operation_location = res.headers.get("operation-location", "")
    if not operation_location:
        raise ValueError(
            "Operation location not found in response headers."
        )
    start_time = time.time()
    while True:
        elapsed_time = time.time() - start_time
        print("Waiting for service response")
        if elapsed_time > timeout_seconds:
            raise TimeoutError(
                f"Operation timed out after {timeout_seconds:.2f} seconds."
            )

        async with aiohttp.ClientSession() as session:
            async with session.get(
                url=operation_location,
                headers={"Ocp-Apim-Subscription-Key": api_key},
            ) as response:
                if response.status >= 400:
                    print(
                        f"Response: {await response.text()}"
                    )
                response.raise_for_status()
                res_json = await response.json()
                result = cast(dict[str, str], res_json)
                status = result.get("status", "").lower()
                if status == "succeeded":
                    print(
                        f"Request result is ready after {elapsed_time:.2f} seconds."
                    )
                    del res_json["analyzeResult"]["pages"]
                    del res_json["analyzeResult"]["content"]
                    return res_json  # pyright: ignore[reportAny]
                elif status == "failed":
                    print(
                        f"Request failed. Reason: {res_json}"
                    )
                    raise RuntimeError("Request failed.")
                await asyncio.sleep(polling_interval_seconds)
