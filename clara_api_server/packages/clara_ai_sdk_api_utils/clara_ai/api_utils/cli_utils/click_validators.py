import ipaddress

import click
from beartype.typing import Union

ip_type = Union[ipaddress.IPv4Address, ipaddress.IPv6Address]


def validate_ip(
        ctx: click.Context, 
        param: click.Parameter, 
        value: str
    ) -> ip_type:
    """Validate an IP address."""
    try:
        return ipaddress.ip_address(value)  # Validates IPv4 or IPv6
    except ValueError as e:
        raise click.BadParameter(f"Invalid IP address: {value}") from e
