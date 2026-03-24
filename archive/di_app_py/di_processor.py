import aiohttp
import time
import asyncio
from msgspec import Struct
from msgspec.json import Decoder, Encoder, decode

class Span(Struct):
    offset: int
    length: int


class BoundingRegion(Struct):
    pageNumber: int
    polygon: list[float]


class Paragraph(Struct):
    spans: list[Span]
    content: str
    boundingRegions: list[BoundingRegion] | None = None
    role: str | None = None


class Cell(Struct):
    rowIndex: int
    columnIndex: int
    content: str
    spans: list[Span]
    boundingRegions: list[BoundingRegion] | None = None
    elements: list[str] | None = None
    rowSpan: int | None = None
    columnSpan: int | None = None
    kind: str | None = None


class Caption(Struct):
    content: str
    spans: list[Span]
    boundingRegions: list[BoundingRegion] | None = None
    elements: list[str] | None = None


class Footnote(Struct):
    content: str
    spans: list[Span]
    boundingRegions: list[BoundingRegion] | None = None
    elements: list[str] | None = None


class Table(Struct):
    rowCount: int
    columnCount: int
    cells: list[Cell]
    spans: list[Span]
    boundingRegions: list[BoundingRegion] | None = None
    caption: Caption | None = None
    footnotes: list[Footnote] | None = None


class Figure(Struct):
    id: str
    spans: list[Span]
    boundingRegions: list[BoundingRegion] | None = None
    elements: list[str] | None = None


class Section(Struct):
    spans: list[Span]
    elements: list[str] | None = None


class AnalyzedResultEssentials(Struct):
    modelId: str
    tables: list[Table] | None = None
    paragraphs: list[Paragraph] | None = None
    sections: list[Section] | None = None
    figures: list[Figure] | None = None


class AnalyzedResultStatus(Struct):
    status: str
    analyzeResult: AnalyzedResultEssentials | None = None

class PollingStatus(Struct):
    status: str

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
    polling_interval_seconds = 5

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
                res_bytes = await response.read()
                status_result = decode(res_bytes, type=AnalyzedResultStatus)
                if status_result.status == "succeeded":
                    print(
                        f"Request result is ready after {elapsed_time:.2f} seconds."
                    )
                    return Decoder().decode(
                        Encoder().encode(
                            decode(
                                res_bytes,
                                type=AnalyzedResultStatus,
                            )
                        )
                    )["analyzeResult"]
                elif status_result.status == "failed":
                    print(
                        f"Request failed. Reason: {await response.text()}"
                    )
                    raise RuntimeError("Request failed.")
                await asyncio.sleep(polling_interval_seconds)
