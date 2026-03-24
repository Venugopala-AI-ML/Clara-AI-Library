import asyncio
import os
import platform
import re
import shutil
from pathlib import Path

import humanfriendly
from beartype.typing import Any, Dict, List

from clara_ai.api_utils.logging.app_logging import LoggerType

__all__ = [
    "get_dir_sizes",
]


async def _get_dir_size_windows_impl(
        path: Path, 
        depth: int,
        logger: LoggerType,
    ) -> List[Dict[str, str]]:
    """Get the size of a directory on Windows.
    
    Args:
        path (Path): The path to the directory.
        depth (int): The depth to search.
        logger (LoggerType): The logger to use.
    
    Returns:
        List[Dict[str, str]]: The sizes found per sub-directory.
    
    """
    from io import StringIO
    args = [
            'diskusage',
            f'/d:{depth}',
            str(path),
        ]
    data_line_pattern = re.compile("^\s*(\S+)\s*(\S+)\s*(\S.*)$")
    o_strm = StringIO()
    err_strm = StringIO()
    coro = asyncio.subprocess.create_subprocess_exec(
        args[0],
        *args[1:],
        stdout=o_strm,
        stderr=err_strm,
        text=True
    )
    completed_process = await coro
    if completed_process.returncode != 0:
        logger.error(
            f"Command '{args}' failed with " 
            f"return code {completed_process.returncode}"
        )
        return {}
    std_out_lines = o_strm.getvalue().splitlines()
    totals_line = std_out_lines[-1]
    usage_table = std_out_lines[:-2]
    usage_table_title_line = usage_table[0]
    match_title = data_line_pattern.match(usage_table_title_line)
    if not match_title:
        logger.error(f"Failed to parse title line: {usage_table_title_line}")
        return {}
    match_groups = match_title.groups()
    usage_table = usage_table[1:]
    usage_table_clean = {x: [] for x in match_groups}
    for line in usage_table:
        match = data_line_pattern.match(line)
        if match:
            mg = match.groups()
            for i in range(len(mg)):
                usage_table_clean[match_groups[i]].append(
                    mg[i].replace(',', '')
                )
        else:
            logger.error(f"Failed to parse line: {line}")
    del usage_table_clean['Files']
    totals_element = totals_line.split()[0]
    total_used, total_avail = totals_element.split('/')
    usage_table_clean['SizeOnDisk'].append(total_used.replace(',', ''))
    usage_table_clean['Directory path'].append("Total Used")
    # usage_table_clean['Files'].append("N/A")
    usage_table_clean['SizeOnDisk'].append(total_avail.replace(',', ''))
    usage_table_clean['Directory path'].append("Total Available")
    
    usage_table_clean['SimpleSize'] = []
    for value in usage_table_clean['SizeOnDisk']:
        val_int = int(value)
        usage_table_clean['SimpleSize'] = (
            humanfriendly.format_size(int(val_int), binary=True)
        )
    sizes = []
    for _, value in usage_table_clean.items():
        sizes.append(len(value))
    set_sizes = set(sizes) 
    if len(set_sizes) != 1:
        logger.error("Inconsistent number of values")
        raise ValueError("Inconsistent number of values")
    num_items = list(set_sizes)[0]
    list_of_dicts = []
    column_mapping = {
        "SizeOnDisk": "Size",
        "Directory path": "Path"
    }
    for i in range(num_items):
        new_entry = {}
        for key in usage_table_clean:
            if key in column_mapping:
                new_entry[column_mapping[key]] = usage_table_clean[key][i]
            else:
                new_entry[key] = usage_table_clean[key][i]
        list_of_dicts.append(new_entry)
    return list_of_dicts


async def _get_dir_size_unix_impl(
        path: Path,
        depth: int,
        logger: LoggerType,
    ) -> List[Dict[str, str]]:
    """Get the size of a directory on Unix.
    
    Args:
        path (Path): The path to the directory.
        depth (int): The depth to search.
        logger (LoggerType): The logger to use.
        
    Returns:
        List[Dict[str, str]]: The sizes found per sub-directory.
    
    """
    from io import StringIO
    args = [
        'du',
        '-b',
        '-d',
        str(depth),
        str(path),
    ]
    result_table = {
        'Size': [],
        'Path': [],
    }
    data_line_pattern = re.compile("^([0-9]+)\s+(\S.+)$")
    o_strm = StringIO()
    err_strm = StringIO()
    coro = asyncio.subprocess.create_subprocess_exec(
        args[0],
        *args[1:],
        stdout=o_strm,
        stderr=err_strm,
        text=True
    )
    completed_process = await coro
    if completed_process.returncode != 0:
        logger.error(
            f"Command '{args}' failed with " 
            f"return code {completed_process.returncode}"
        )
        return {}
    std_out_lines = o_strm.getvalue().splitlines()
    for line in std_out_lines:
        match = data_line_pattern.match(line)
        if match:
            mg = match.groups()
            result_table['Size'].append(int(mg[0]))
            result_table['Path'].append(mg[1])
        else:
            logger.error(f"Failed to parse line: {line}")
    total, used, free = shutil.disk_usage(path)
    result_table['Size'].append(int(used))
    result_table['Path'].append("Total Used")
    result_table['Size'].append(int(total))
    result_table['Path'].append("Total Available")
    
    sizes = []
    for _, value in result_table.items():
        sizes.append(len(value))
    set_sizes = set(sizes) 
    if len(set_sizes) != 1:
        logger.error("Inconsistent number of values")
        raise ValueError("Inconsistent number of values")
    num_items = list(set_sizes)[0]
    list_of_dicts = []
    for i in range(num_items):
        new_entry = {}
        for key in result_table:
            new_entry[key] = result_table[key][i]
        list_of_dicts.append(new_entry)
    return list_of_dicts


async def get_dir_sizes(
    logger: LoggerType,
    depth: int = 2,
) -> List[Dict[str, Any]]:
    """Get the size of a directory.
    
    Args:
        logger (LoggerType): The logger to use.
        depth (int): The depth to search.
    
    Returns:
        List[Dict[str, Any]]: The sizes found per sub-directory.
    
    """
    logger.info(f"Retrieving storage used for path with depth {depth}")
    path = Path(Path(os.getcwd()).parts[0])

    if platform.system() == "Windows":
        dir_size = await _get_dir_size_windows_impl(path, depth, logger=logger)
    else:
        dir_size = await _get_dir_size_unix_impl(path, depth, logger=logger)
    return dir_size