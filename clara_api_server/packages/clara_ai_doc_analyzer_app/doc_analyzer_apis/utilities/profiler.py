import asyncio
import cProfile
import os
import pstats
from datetime import datetime

# import io
from functools import wraps
from os import environ as env
from pathlib import Path

# from fastapi import BackgroundTasks

# from azure.storage.blob import BlobServiceClient

# from chat_app.utilities.utils import upload_files

PROFILE_STATS = "profiler_stats"
DIR_PROFILER_STATS = Path(PROFILE_STATS)
CUMULATIVE = "cumulative"


def store_in_fs(profiler, func, sort_by, lines):
    func_dir = DIR_PROFILER_STATS / func.__name__
    func_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    prof_file = func_dir / f"{func.__name__}_{timestamp}_cpu.prof"
    stats = pstats.Stats(profiler)
    stats.sort_stats(sort_by).print_stats(lines)
    profiler.dump_stats(prof_file)

# def store_in_azure_blob_as_bytes(profiler, func, sort_by, lines):
#     # Create a StringIO object to hold the profiler stats
#     profiler_output = io.StringIO()

#     stats = pstats.Stats(profiler)
#     stats.sort_stats(sort_by).print_stats(lines, stream=profiler_output)

#     # Reset the StringIO object's cursor to the beginning
#     profiler_output.seek(0)

#     # Create a BlobServiceClient object using the Azure Storage connection string
#     blob_service_client = BlobServiceClient(
#         az_config.STORAGE_ACCOUNT_URL, credential=az_config.STORAGE_KEY)

#     container_client = blob_service_client.get_container_client(
#         container="auditchat-profile-stats")
#     timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
#     blob_client = container_client.get_blob_client(
#         f"{PROFILE_STATS}/{func.__name__}/{func.__name__}_{timestamp}_cpu.prof")

#     # Upload the profiler stats to the blob in Azure Storage
#     blob_client.upload_blob(profiler_output.read())


def profile(func, sort_by=CUMULATIVE, lines=20, storage_type="fs"):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if asyncio.iscoroutinefunction(func):
            async def async_wrapper():
                if not env.get("ENABLE_PROFILING", 'False').lower() in ('true', '1'):
                    result = await func(*args, **kwargs)
                print('profiling enabled...')
                with cProfile.Profile() as profiler:
                    result = await func(*args, **kwargs)

                if storage_type == "fs":
                    store_in_fs(profiler, func, sort_by, lines)
                return result
            return async_wrapper()
        else:
            if not env.get("ENABLE_PROFILING", 'False').lower() in ('true', '1'):
                result = func(*args, **kwargs)
            print('profiling enabled...')
            with cProfile.Profile() as profiler:
                result = func(*args, **kwargs)

            if storage_type == "fs":
                store_in_fs(profiler, func, sort_by, lines)
            return result

    return wrapper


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
