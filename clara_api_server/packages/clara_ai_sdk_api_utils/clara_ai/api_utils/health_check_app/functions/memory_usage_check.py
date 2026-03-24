import humanfriendly
import psutil
from beartype.typing import Any, Dict, List

from clara_ai.api_utils.logging.app_logging import LoggerType


async def process_list(logger: LoggerType) -> List[Dict[str, Any]]:
    """Get the list of processes and their memory usage."""
    process_list = []
    for proc in psutil.process_iter(['pid', 'name', 'memory_info']):
        try:
            process_list.append({
                'pid': proc.info['pid'],
                'name': proc.info['name'],
                'memory_usage': humanfriendly.format_size(
                    proc.info['memory_info'].rss
                )
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    logger.debug(f"Process List: {process_list}")
    return process_list