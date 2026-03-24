import cProfile
import os
import pstats
from datetime import datetime
from functools import wraps
from pathlib import Path

PROFILE_STATS = "profiler_stats"
DIR_PROFILER_STATS = Path(PROFILE_STATS)
CUMULATIVE = "cumulative"
ENABLE_PROFILING = True


def store_in_fs(profiler, func, sort_by, lines):
    func_dir = DIR_PROFILER_STATS / func.__name__
    func_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    prof_file = func_dir / f"{func.__name__}_{timestamp}_cpu.prof"
    stats = pstats.Stats(profiler)
    stats.sort_stats(sort_by).print_stats(lines)
    profiler.dump_stats(prof_file)


def profile(func=None, *, sort_by=CUMULATIVE, lines=5000):
    if not ENABLE_PROFILING:
        return func

    def decorator(f):
        if callable(f) and hasattr(f, "__code__") and f.__code__.co_flags & 0x80:  # Check if async
            @wraps(f)
            async def async_wrapper(*args, **kwargs):
                print('Enabled: ', ENABLE_PROFILING)
                print('Profiling enabled for async function...')
                with cProfile.Profile() as profiler:
                    result = await f(*args, **kwargs)
                    store_in_fs(profiler, f, sort_by, lines)
                return result
            return async_wrapper
        else:
            @wraps(f)
            def wrapper(*args, **kwargs):
                print('Enabled: ', ENABLE_PROFILING)
                print('Profiling enabled...')
                with cProfile.Profile() as profiler:
                    result = f(*args, **kwargs)
                    store_in_fs(profiler, f, sort_by, lines)
                return result
            return wrapper

    if func is None:
        return decorator
    return decorator(func)


def join_prof_files(func_name):
    directory = os.path.join("profiler_stats", func_name)
    prof_files = [f for f in os.listdir(directory) if f.endswith(".prof")]

    if not prof_files:
        print(f"No .prof files found for function {func_name}")
        return

    # Load the first .prof file
    stats = pstats.Stats(os.path.join(directory, prof_files[0]))

    # Add the stats from the other .prof files
    for prof_file in prof_files[1:]:
        stats.add(os.path.join(directory, prof_file))

    # Save the combined stats to a new .prof file
    stats.dump_stats(os.path.join(directory, f"{func_name}_combined.prof"))
