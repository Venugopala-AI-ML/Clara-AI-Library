from io import StringIO

from rich.console import Console
from rich.pretty import Pretty


def obj_to_rich_pretty_str(obj: object, **kwargs) -> str:
    """Render a Pydantic model as a Rich-formatted string without color codes."""
    buffer = StringIO()
    console = Console(file=buffer, color_system=None, force_terminal=False, width=80)
    console.print(Pretty(obj, **kwargs))
    return buffer.getvalue().rstrip()