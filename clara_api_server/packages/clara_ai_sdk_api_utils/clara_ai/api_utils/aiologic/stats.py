from aiologic import CapacityLimiter


def get_limiter_stats(
        limiter: CapacityLimiter
    ) -> dict[str, str | int | float]:
    """Get statistics from a CapacityLimiter.
    
    :param limiter: The CapacityLimiter instance.
    :return: A dictionary with statistics.
    """
    return {
        'total_tokens': limiter.total_tokens,
        'available_tokens': limiter.available_tokens,
        'borrowed_tokens': limiter.borrowed_tokens,
        'waiting': limiter.waiting,
        'borrowers': [repr(x) for x in limiter.borrowers],
    }
