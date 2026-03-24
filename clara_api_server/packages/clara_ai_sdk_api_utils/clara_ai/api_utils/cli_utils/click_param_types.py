import os
import pathlib

import click
import humanfriendly
from beartype.typing import Any, Dict, List, Optional, Union


class PathlibPath(click.ParamType):
    """Custom Click ParamType for handling pathlib.Path objects.

    This class allows for the validation of file and directory paths, as well as
    checking for existence, readability, and writability of the paths. It also
    provides options for resolving the path to its absolute form and allowing
    specific characters (like '-') in the path.

    Attributes:
        exists (bool): If True, the path must exist.
        file_okay (bool): If True, file paths are allowed.
        dir_okay (bool): If True, directory paths are allowed.
        writable (bool): If True, the path must be writable.
        readable (bool): If True, the path must be readable.
        resolve_path (bool): If True, resolve the path to its absolute form.
        allow_dash (bool): If True, allow '-' as a valid path.

    """

    name = "path"

    def __init__(
        self,
        exists: bool = False,
        file_okay: bool = True,
        dir_okay: bool = True,
        writable: bool = False,
        readable: bool = True,
        resolve_path: bool = False,
        allow_dash: bool = False,
    ) -> None:
        """Initialize the PathlibPath parameter type.

        Args:
            exists (bool): If True, the path must exist.
            file_okay (bool): If True, file paths are allowed.
            dir_okay (bool): If True, directory paths are allowed.
            writable (bool): If True, the path must be writable.
            readable (bool): If True, the path must be readable.
            resolve_path (bool): If True, resolve the path to its absolute form.
            allow_dash (bool): If True, allow '-' as a valid path.

        """
        self.exists = exists
        self.file_okay = file_okay
        self.dir_okay = dir_okay
        self.writable = writable
        self.readable = readable
        self.resolve_path = resolve_path
        self.allow_dash = allow_dash

    def convert(  # noqa: C901
            self,
            value: str,
            param: click.Parameter,
            ctx: click.Context
        ) -> pathlib.Path:
        """Convert the input value into a pathlib.Path object.

        Args:
            value (str): The input value to convert.
            param (click.Parameter): The parameter being processed.
            ctx (click.Context): The context of the command line interface.

        Returns:
            pathlib.Path: The converted path object.

        Raises:
            click.BadParameter: If the conversion fails or if the path does not 
                meet the specified criteria.

        """
        # Strip surrounding quotes that might be passed literally
        if isinstance(value, str):
            value = value.strip('"').strip("'")
        try:
            p = pathlib.Path(value)
        except Exception as e:
            self.fail(f"{value!r} is not a valid path: {e}", param, ctx)

        if self.resolve_path:
            try:
                p = p.resolve(strict=False)
            except Exception as e:
                self.fail(f"Could not resolve path {value!r}: {e}", param, ctx)

        if self.allow_dash and value == "-":
            return p

        if self.exists and not p.exists():
            self.fail(f"Path {p} does not exist.", param, ctx)

        if not self.file_okay and p.is_file():
            self.fail(f"File paths are not allowed: {p}", param, ctx)

        if not self.dir_okay and p.is_dir():
            self.fail(f"Directory paths are not allowed: {p}", param, ctx)

        if self.readable and not os.access(p, os.R_OK):
            self.fail(f"Path is not readable: {p}", param, ctx)

        if self.writable and not os.access(p, os.W_OK):
            self.fail(f"Path is not writable: {p}", param, ctx)

        return p


class DictOptionParam(click.ParamType):
    """Custom Click ParamType for handling dictionaries with specific value types."""
    name = "dictoption"

    # For filterable metadata
    def convert(self, value: str, param: Optional[click.Parameter], ctx: Optional[click.Context]) -> Union[str, Dict[str, Optional[List[str]]], None]:
        """Convert the input value into str, List[str], or None."""

        # If '=' exists, split into key and value
        if '=' in value:
            key, val = value.split('=', 1)  # Split into key and value at first `=`

            # If no value after '=', treat it as None
            if not val:
                return {key: None}

            # If value contains a comma, split it into a list
            if ',' in val:
                return {key: val.split(',')}

            # If value is a single item (without commas), return as string (not list)
            return {key: val}

        # If no '=' but contains ',', treat it as a list
        elif ',' in value:
            return value.split(',')

        # Handle empty string as None
        elif value == '':
            return None

        # If none of the above, just return the string as-is
        return value


class MemorySizeParam(click.ParamType):
    """Click Parameter for memory size values."""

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


class DictAnyAnyParamType(click.ParamType):
    """Custom Click ParamType for validating and parsing JSON strings into Dict[Any, Any]."""

    name = "dict_any_any"

    def convert(self, value, param, ctx) -> Dict[Any, Any]:
        """Convert the input value into a dictionary."""
        from clara_ai.datamodels import json
        try:
            # Parse the JSON string
            parsed = json.loads(value)
            # Ensure the parsed value is a dictionary
            if not isinstance(parsed, dict):
                self.fail(f"Invalid input: Expected a JSON object, got {type(parsed).__name__}.", param, ctx)
            return parsed
        except json.JSONDecodeError as e:
            self.fail(f"Invalid JSON: {e}", param, ctx)