import asyncio
import random


async def sleep_with_jitter(base: float, jitter_pct: float = 0.2) -> None:
    jitter = base * random.uniform(0, jitter_pct)
    await asyncio.sleep(max(base + jitter, 0))
