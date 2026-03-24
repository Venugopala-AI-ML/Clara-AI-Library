
import click
from beartype.typing import Optional

from clara_ai.api_utils.cli_utils.click_validators import ip_type, validate_ip
from clara_ai.api_utils.cli_utils.ray_main import MemorySizeParam, ray_main
from clara_ai.api_utils.health_check_app.health_controller import (
    HealthCheckAppControllerDeployment,
)
from rag_app.configs.env_config import API_SERVICE_URL, STATUS_SERVICE_URL
from rag_app.rag.rag_controller import RagAppControllerDeployment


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
    apps = [
        (
            RagAppControllerDeployment.bind(), 
            "rag_app", 
            API_SERVICE_URL
        )
    ]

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
