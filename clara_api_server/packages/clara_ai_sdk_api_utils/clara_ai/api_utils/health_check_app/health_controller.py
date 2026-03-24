from functools import lru_cache
from pathlib import Path

import ray
import ray.serve
from beartype.typing import Dict, List
from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse

from clara_ai.api_utils.health_check_app.health_middleware import (
    HealthCheckApplicationMiddleware,
)
from clara_ai.api_utils.health_check_app.health_service import (
    HealthCheckService,
)
from clara_ai.api_utils.health_check_app.models.request_dto import (
    HealthCheckDTO,
)
from rag_app.utilities.response_wrapper import ResponseDTO

health_fastapi_app = FastAPI()

health_fastapi_app.add_middleware(HealthCheckApplicationMiddleware)

@ray.serve.deployment(ray_actor_options={"num_cpus": 0.1})
@ray.serve.ingress(health_fastapi_app)
class HealthCheckAppControllerDeployment:
    """Health Check Controller Deployment."""
    
    def __init__(self) -> None:
        """Initialize the Health Check Controller."""
        import logging

        from ray.serve import get_replica_context

        from clara_ai.api_utils.logging.ray_log_handler import RayLogHandler
        replica_context = get_replica_context()
        self.logger, self.log_handler = RayLogHandler.get_handled_logger(
            fallback_name=f"HealthCheckController-{replica_context.replica_tag}",
            log_level=logging.INFO
        )
        self.dir_path_size_cache = {}
        self.file_path_size_cache = {}
        self.logger.info("Health Check Controller Initialized")
    
    @health_fastapi_app.get("/", include_in_schema=False)
    async def redirect_to_docs(self, request: Request) -> RedirectResponse:
        """Redirect to the API documentation."""
        from urlpath import URL
        current_url = request.url
        redirect_url = URL(
            f"{current_url.scheme}://{current_url.netloc}{current_url.path}"
        ) / "docs"
        return RedirectResponse(url=str(redirect_url))
    
    @health_fastapi_app.post("/health-check")
    async def health_check(
            self, payload: HealthCheckDTO
            ) -> ResponseDTO:
        """Perform a health check."""
        if not payload.test_with_remote_worker:
            result = True
        else:
            result = await HealthCheckService.health_check.remote(payload, self.logger)
        return ResponseDTO(
            data=result,
            message="Health check completed successfully",
        )

    @health_fastapi_app.get("/resources")
    async def resources(self) -> ResponseDTO:
        """Return the total resources."""
        return ResponseDTO(
            data=ray.cluster_resources(),
            message="Resource Totals",
        )

    @health_fastapi_app.get("/resources-available")
    async def resources_available(self) -> ResponseDTO:
        """Return the available resources."""
        return ResponseDTO(
            data=ray.available_resources(),
            message="Resources Available",
        )

    @health_fastapi_app.get("/process-list")
    async def process_list(self) -> ResponseDTO:
        """Return the process list."""
        import humanfriendly
        import psutil
        self.logger.info("Retrieving process list")
        processes = []
        for process in psutil.process_iter(['pid', 'name', 'memory_info', 'cpu_percent', 'status']):
            try:
                processes.append({
                    'pid': process.info['pid'],
                    'name': process.info['name'],
                    'memory': process.info['memory_info'].rss,  # Memory in bytes (Resident Set Size)
                    'memory(simple)': humanfriendly.format_size(process.info['memory_info'].rss, binary=True),  # Memory in human-readable format
                    'cpu_percent': process.info['cpu_percent'],  # CPU usage percentage,
                    'status': process.info['status'],  # Process status (e.g., 'running', 'sleeping', 'zombie')
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                # Skip processes that no longer exist or cannot be accessed
                continue
        processes = sorted(
            processes,
            key=lambda p: (-p['cpu_percent'], -p['memory'])  # Negative for descending order
        )
        return ResponseDTO(
            data=processes,
            message="Process List",
        )

    def get_dir_size_windows_impl(
            self, 
            path: Path, 
            depth: int
        ) -> List[Dict[str, str]]:
        """Get the size of a directory on Windows.
        
        Args:
            path (Path): The path to the directory.
            depth (int): The depth to search.
        
        Returns:
            List[Dict[str, str]]: The sizes found per sub-directory.
        
        """
        import re
        import subprocess

        import humanfriendly
        import pandas as pd
        from beartype.typing import Any
        args = [
            'diskusage',
            f'/d:{depth}',
            str(path),
        ]
        data_line_pattern = re.compile("^\s*(\S+)\s*(\S+)\s*(\S.*)$")
        completed_process = subprocess.run(args=args, capture_output=True)
        std_out_lines = completed_process.stdout.decode().splitlines()
        totals_line = std_out_lines[-1]
        usage_table = std_out_lines[:-2]
        usage_table_title_line = usage_table[0]
        match_title = data_line_pattern.match(usage_table_title_line)
        if not match_title:
            self.logger.error(f"Failed to parse title line: {usage_table_title_line}")
            return {}
        match_groups = match_title.groups()
        usage_table = usage_table[1:]
        usage_table_clean = {x:[] for x in match_groups}
        for line in usage_table:
            match = data_line_pattern.match(line)
            if match:
                mg = match.groups()
                for i in range(len(mg)):
                    usage_table_clean[match_groups[i]].append(mg[i])
            else:
                self.logger.error(f"Failed to parse line: {line}")
        totals_element = totals_line.split()[0]
        total_used, total_avail = totals_element.split('/')
        usage_table_clean['SizeOnDisk'].append(total_used)
        usage_table_clean['Directory path'].append("Total Used")
        usage_table_clean['SizeOnDisk'].append(total_avail)
        usage_table_clean['Directory path'].append("Total Available")

        df: pd.DataFrame = pd.DataFrame(usage_table_clean)
        del df['Files']
        df.rename(columns={'SizeOnDisk': 'Size', 'Directory path': 'Path'}, inplace=True)
        df['Size'] = df['Size'].str.replace(',', '')
        df['SimpleSize'] = df['Size'].apply(
            lambda x: humanfriendly.format_size(int(x), binary=True)
        )
        result_list: list[dict[str, Any]] = df.to_dict(orient='records')
        return result_list

    def get_dir_size_unix_impl(
            self, 
            path: Path,
            depth: int
        ) -> List[Dict[str, str]]:
        """Get the size of a directory on Unix.
        
        Args:
            path (Path): The path to the directory.
            depth (int): The depth to search.
            
        Returns:
            List[Dict[str, str]]: The sizes found per sub-directory.
        
        """
        import re
        import shutil
        import subprocess

        import humanfriendly
        import pandas as pd
        from beartype.typing import Any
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
        completed_process = subprocess.run(args=args, capture_output=True)
        std_out_lines = completed_process.stdout.decode().splitlines()
        for line in std_out_lines:
            match = data_line_pattern.match(line)
            if match:
                mg = match.groups()
                result_table['Size'].append(mg[0])
                result_table['Path'].append(mg[1])
            else:
                self.logger.error(f"Failed to parse line: {line}")
        total, used, free = shutil.disk_usage(path)
        result_table['Size'].append(str(used))
        result_table['Path'].append("Total Used")
        result_table['Size'].append(str(total))
        result_table['Path'].append("Total Available")
        df = pd.DataFrame(result_table)
        df['SimpleSize'] = df['Size'].apply(
            lambda x: humanfriendly.format_size(int(x), binary=True)
        )
        result_list: list[dict[str, Any]] = df.to_dict(orient='records')
        return result_list

    @health_fastapi_app.get("/storage-used")
    async def storage_used(self, depth: int = 2) -> ResponseDTO:
        """Return the storage used for the specified path.

        If no path is provided, it defaults to the root directory.
        """
        import os
        import platform
        self.logger.info(f"Retrieving storage used for path with depth {depth}")
        path = Path(Path(os.getcwd()).parts[0])

        if platform.system() == "Windows":
            dir_size = self.get_dir_size_windows_impl(path, depth)
        else:
            dir_size = self.get_dir_size_unix_impl(path, depth)
        return ResponseDTO(
            data=dir_size,
            message="Storage Used",
        )