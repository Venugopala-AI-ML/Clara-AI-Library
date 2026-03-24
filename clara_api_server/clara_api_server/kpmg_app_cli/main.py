
import click
import ray
import ray.serve
from beartype.door import die_if_unbearable
from beartype.typing import List, Optional, Tuple

from clara_ai.api_utils.cli_utils.click_param_types import MemorySizeParam
from clara_ai.api_utils.cli_utils.click_validators import ip_type, validate_ip
from clara_ai.api_utils.cli_utils.ray_support.ray_main import (
    ray_main,
)
from kpmg_app_cli.ray_package_utils import (
    collect_package_modules,
    collect_ray_serve_applications,
)


@click.command
@click.option(
    "--host",
    callback=validate_ip,
    default="0.0.0.0",
    help="IP address to bind to; defaults to 0.0.0.0",
)
@click.option(
    "--port",
    type=click.types.IntRange(0, 65535),
    default=5000,
    help="Port number to listen on; defaults to 5000",
)
@click.option(
    "--dash-host",
    callback=validate_ip,
    default="0.0.0.0",
    help="IP address to bind the dashboard to; defaults to 0.0.0.0",
)
@click.option(
    "--dash-port",
    type=click.types.IntRange(0, 65535),
    default=8265,
    help="Port number to listen on for the dashboard; defaults to 8265",
)
@click.option(
    "--num-cpu",
    type=click.types.IntRange(1, None),
    default=None,
    help="Number of CPUs to allocate to the Ray cluster",
)
@click.option(
    "--memory",
    type=MemorySizeParam(),
    default=None,
    help="Amount of memory to allocate to the Ray cluster",
)
def main(
    host: ip_type, 
    port: int, 
    dash_host: ip_type, 
    dash_port: int,
    num_cpu: Optional[int] = None,
    memory: Optional[int] = None,
) -> None:
    """Start Ray Server with dashboard and Ray Serve and deploy apps."""
    _, app_modules = zip(*collect_package_modules(), strict=True)
    apps: List[Tuple[ray.serve.Application, str, str]] = []
    for app_module in app_modules:
        collected_apps = collect_ray_serve_applications(app_module)
        die_if_unbearable(
            collected_apps, List[Tuple[ray.serve.Application, str, str]]
        )
        apps.extend(collected_apps)
    die_if_unbearable(apps, List[Tuple[ray.serve.Application, str, str]])
    ray_main(
        host=host,
        port=port,
        dash_host=dash_host,
        dash_port=dash_port,
        apps=apps,
        num_cpu=num_cpu,
        memory=memory,
    )


if __name__ == "__main__":
    main()
