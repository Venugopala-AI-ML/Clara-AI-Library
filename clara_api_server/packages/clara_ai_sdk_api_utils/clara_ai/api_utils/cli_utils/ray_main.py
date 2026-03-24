"""Main module for initializing and running Ray Serve applications.

This module provides a `main` function that sets up and runs Ray Serve applications
with specified configurations for host, port, dashboard, and applications.
Functions:
    main: Entry point for configuring and running Ray Serve applications.
Dependencies:
    - ray
    - ray.serve
    - beartype.typing
    - clara_ai.api_utils.cli_utils.click_validators
    - clara_ai.api_utils.cli_utils.shutdown_handlers
"""

import asyncio
import logging
import os
import sys
from pathlib import Path

import click
import humanfriendly
import psutil
import ray
import ray.serve
from beartype import beartype
from beartype.typing import (
    Any,
    Dict,
    Generator,
    Iterable,
    Optional,
    Tuple,
    Union,
)

from clara_ai.api_utils.cli_utils.click_validators import ip_type
from clara_ai.api_utils.cli_utils.shutdown_handlers import wait_for_shutdown
from clara_ai.api_utils.health_check_app.health_controller import (
    HealthCheckAppControllerDeployment,
)
from clara_ai.api_utils.logging.app_logging import get_logger
from clara_ai.api_utils.logging.log_aggregator import (
    LogAggregator,
    get_or_create_log_aggregator,
)
from clara_ai.api_utils.logging.log_consumer_thread_instance import (
    start_log_consumer_thread,
    stop_log_consumer_thread,
)

__all__ = ["ray_main"]


class MemorySizeParam(click.ParamType):
    name = "size"

    def convert(
        self,
        value: str,
        param: Optional[click.Parameter],
        ctx: Optional[click.Context],
    ) -> int:
        """Convert the input value to an integer.

        Int represents the size in bytes
        """
        try:
            # Use humanfriendly to parse the size string
            return humanfriendly.parse_size(value)
        except humanfriendly.InvalidSize as e:
            self.fail(f"{value} is not a valid size. {e}", param, ctx)

    # def convert(
    #         self,
    #         value: str,
    #         param: Optional[click.Parameter],
    #         ctx: Optional[click.Context],
    #     ) -> int:
    #     """Convert the input value to an integer.

    #     Int represents the size in bytes
    #     """
    #     try:
    #         # Parse the size string manually
    #         units = {"B": 1, "KB": 1024, "MB": 1024**2, "GB": 1024**3, "TB": 1024**4}
    #         value = value.upper().strip()
    #         for unit in units:
    #             if value.endswith(unit):
    #                 number = float(value[:-len(unit)].strip())
    #                 return int(number * units[unit])
    #         self.fail(f"{value} is not a valid size (e.g., 8GB, 512MB).", param, ctx)
    #     except ValueError:
    #         self.fail(f"{value} is not a valid size (e.g., 8GB, 512MB).", param, ctx)


@beartype
def ray_main_setup(
    host: ip_type,
    port: int,
    dash_host: ip_type,
    dash_port: int,
    apps: Iterable[Tuple[ray.serve.Application, str, str]],
    num_cpu: Optional[int] = None,
    memory: Optional[int] = None,
) -> Dict[str, Any]:
    """Start Ray Server with dashboard and Ray Serve and deploy apps."""
    local_logger = get_logger(
        logger_name="DriverProcess",
        log_level=logging.INFO,
        # environment=os.environ['ENVIRONMENT']
    )
    if num_cpu is not None:
        local_logger.info(f"Number of CPUs manually allocated: {num_cpu}")
    else:
        local_logger.info(
            f"Ray will determine cpus. Available: {os.cpu_count()}"
        )
    if memory is not None:
        local_logger.info(
            f"Total memory manually allocated: {humanfriendly.format_size(memory)}"
        )
    else:
        humansize = humanfriendly.format_size(psutil.virtual_memory().total)
        local_logger.info(
            "Ray will determine memory. " f"Available: {humansize}"
        )
    local_logger.propagate = False
    logging_config = ray.LoggingConfig(
        encoding="TEXT", log_level="INFO"  # or 'text' for plain text logs
    )
    # set_up_ray_logging()
    log_path = Path("./ray_logs").resolve()
    local_logger.info("Starting Ray Core")
    ray.init(
        log_to_driver=True,
        configure_logging=False,
        logging_config=logging_config,
        ignore_reinit_error=False,
        include_dashboard=True,
        dashboard_host=str(dash_host),
        dashboard_port=dash_port,
        _temp_dir=str(log_path),
        num_cpus=num_cpu,
        _memory=memory,
        # resources={"CPU": num_cpu, "memory": memory},
        # runtime_env={"worker_process_setup_hook": set_up_ray_logging},
    )
    log_aggregator: LogAggregator = (
        get_or_create_log_aggregator()
    )  # noqa: F841
    start_log_consumer_thread()
    # local_handled_logger = RayLogHandler.get_handled_logger(
    #     logger_name='DriverHandledLogger',
    #     log_level=logging.INFO
    # )
    serve_http_options = {"host": str(host), "port": port}
    local_logger.info("Starting Ray Serve")
    ray.serve.start(http_options=serve_http_options)
    local_logger.info("Starting Deployables")
    app_name: str
    app_path: str
    app_obj: ray.serve.Application
    for app_obj, app_name, app_path in apps:
        ray.serve.run(target=app_obj, name=app_name, route_prefix=app_path)
    ray.serve.run(
        target=HealthCheckAppControllerDeployment.bind(),
        name="health_check_app",
        route_prefix="/status/api",
    )
    local_logger.info("Start-Up Complete")
    return {
        "logger": local_logger,
        "log_path": log_path,
    }


@beartype
def ray_main_teardown(pytest_mode: bool = False) -> None:
    from clara_ai.api_utils.cli_utils.shutdown_handlers import shutdown_ray

    stop_log_consumer_thread()
    if pytest_mode:
        shutdown_ray()
    if not pytest_mode:
        sys.exit(0)  # Ensure clean exit


@beartype
def ray_main(
    host: ip_type,
    port: int,
    dash_host: ip_type,
    dash_port: int,
    apps: Iterable[Tuple[ray.serve.Application, str, str]],
    num_cpu: Optional[int] = None,
    memory: Optional[int] = None,
) -> None:
    """Start Ray Serve applications. and wait for shutdown.

    Args:
        host: The IP address to bind the Ray Serve HTTP server.
        port: The port to bind the Ray Serve HTTP server.
        dash_host: The IP address to bind the Ray Serve dashboard.
        dash_port: The port to bind the Ray Serve dashboard.
        apps: A list of tuples containing the Ray Serve application, name, and path.
        num_cpu: The number of CPUs to allocate to the Ray Serve HTTP server.
        memory: The amount of memory to allocate to the Ray Serve HTTP server.

    """
    local_vars = ray_main_setup(
        host=host,
        port=port,
        dash_host=dash_host,
        dash_port=dash_port,
        apps=apps,
        num_cpu=num_cpu,
        memory=memory,
    )
    local_logger = local_vars["logger"]
    local_logger.info("Main Thread going to wait for shutdown")
    asyncio.run(wait_for_shutdown())
    ray_main_teardown()
