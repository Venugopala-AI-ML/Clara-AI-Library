"""Example of how to set up linting and testing using pylint, ruff, and pytest.

This script defines several Nox sessions for running different linting and
testing tools:
- `pylint`: Runs pylint with default arguments, which can be overridden.
- `pylint_error`: Runs pylint to check for errors and fatal messages only.
- `pylint_warn`: Runs pylint to check for warnings only.
- `pylint_convention`: Runs pylint to check for convention messages only.
- `pylint_refactor`: Runs pylint to check for refactor messages only.
- `ruff`: Runs ruff with default arguments, which can be overridden.
- `test`: Runs pytest with default arguments, which can be overridden.

Each session can optionally write its output to a file by including 'tofile' in
the session arguments.
"""

import sys
from typing import Optional

import nox
import rich
import rich.color
import rich.console
import rich.pretty
from nox import Session

rich_console_out = rich.console.Console(file=sys.stdout)
rich_console_err = rich.console.Console(file=sys.stderr)
rich.pretty.install(console=rich_console_out)
rich.pretty.install(console=rich_console_err)


def run_tool(
    session: Session,
    tool_arg: str,
    default_args: list[str],
    user_args: list[str],
    outfile: Optional[str] = None,
) -> None:
    """Run a specified tool with given arguments and optionally write output to a file.

    Args:
        session (Session): The Nox session object.
        tool_arg (str): The command-line tool to run (e.g., 'pylint', 'ruff').
        default_args (list[str]): Default arguments to pass to the tool.
        user_args (list[str]): Additional user-provided arguments to pass to
            the tool.
        outfile (Optional[str]): The file to write output to, if specified.

    Returns:
        None

    """  # noqa: E501
    if outfile is not None:
        rich_console_out.print(
            f"This session writes its output to a file.\n"
            f"Please refer to the content of {outfile}",
            style="bold yellow",
        )
        with open(outfile, encoding="utf8", mode="w") as f:
            # Run pylint with provided arguments
            session.run(
                tool_arg, *default_args, *user_args, stdout=f, stderr=f
            )
    else:
        session.run(tool_arg, *default_args, *user_args)


def check_for_tofile(session: Session) -> bool:
    """Check if the 'tofile' argument is present in the session's args.

    If 'tofile' is found, it removes the argument from the list and returns
    True. Otherwise, it returns False.

    Args:
        session (Session): The Nox session object containing positional
        arguments.

    Returns:
        bool: True if 'tofile' is found and removed, False otherwise.

    """
    if "tofile" in session.posargs:
        i = session.posargs.index("tofile")
        session.posargs.pop(i)
        return True
    return False


@nox.session(venv_backend="none")
def pylint(session: Session) -> None:
    """Run pylint with dynamic arguments."""
    # Default pylint arguments (can be overridden)
    default_args = [
        "."
    ]
    if check_for_tofile(session):
        outfile = "lintresult.pylint.txt"
    else:
        outfile = None
    # Allow passing additional arguments via `nox -s lint -- arg1 arg2`
    user_args = session.posargs if session.posargs else []
    run_tool(
        session=session,
        tool_arg="pylint",
        outfile=outfile,
        default_args=default_args,
        user_args=user_args,
    )


@nox.session(venv_backend="none")
def pylint_error(session: Session) -> None:
    """Run pylint with dynamic arguments."""
    # Default pylint arguments (can be overridden)
    default_args = [
        "--disable=all",
        "--enable=E,F",
    ]
    if check_for_tofile(session):
        outfile = "lintresult.pylint.errors.txt"
    else:
        outfile = None
    # Allow passing additional arguments via `nox -s lint -- arg1 arg2`
    user_args = session.posargs if session.posargs else []
    run_tool(
        session=session,
        tool_arg="pylint",
        outfile=outfile,
        default_args=default_args,
        user_args=user_args,
    )


@nox.session(venv_backend="none")
def pylint_warn(session: Session) -> None:
    """Run pylint with dynamic arguments."""
    # Default pylint arguments (can be overridden)
    default_args = [
        "--disable=all",
        "--enable=W",
    ]
    if check_for_tofile(session):
        outfile = "lintresult.pylint.warnings.txt"
    else:
        outfile = None
    # Allow passing additional arguments via `nox -s lint -- arg1 arg2`
    user_args = session.posargs if session.posargs else []
    run_tool(
        session=session,
        tool_arg="pylint",
        outfile=outfile,
        default_args=default_args,
        user_args=user_args,
    )


@nox.session(venv_backend="none")
def pylint_convention(session: Session) -> None:
    """Run pylint with dynamic arguments."""
    # Default pylint arguments (can be overridden)
    default_args = [
        "--disable=all",
        "--enable=C",
    ]
    if check_for_tofile(session):
        outfile = "lintresult.pylint.conventions.txt"
    else:
        outfile = None
    # Allow passing additional arguments via `nox -s lint -- arg1 arg2`
    user_args = session.posargs if session.posargs else []
    run_tool(
        session=session,
        tool_arg="pylint",
        outfile=outfile,
        default_args=default_args,
        user_args=user_args,
    )


@nox.session(venv_backend="none")
def pylint_refactor(session: Session) -> None:
    """Run pylint with dynamic arguments."""
    # Default pylint arguments (can be overridden)
    default_args = [
        "--disable=all",
        "--enable=R",
    ]
    if check_for_tofile(session):
        outfile = "lintresult.pylint.refactor.txt"
    else:
        outfile = None
    # Allow passing additional arguments via `nox -s lint -- arg1 arg2`
    user_args = session.posargs if session.posargs else []
    run_tool(
        session=session,
        tool_arg="pylint",
        outfile=outfile,
        default_args=default_args,
        user_args=user_args,
    )


@nox.session(venv_backend="none")
def ruff(session: Session) -> None:
    """Run ruff with default and user-provided arguments.

    This function allows running ruff with a combination of default arguments
    and additional arguments provided by the user via the command line.

    Args:
        session (Session): The Nox session object that provides context for
        the linting run.

    """
    # Default ruff arguments (can be overridden)
    default_args_show = [
        "check",
        "--show-fixes",
        "--exit-zero"
    ]
    default_args_stats = [
        "check",
        "--statistics"
    ]
    if check_for_tofile(session):
        outfile = "lintresult.ruff.txt"
    else:
        outfile = None
    user_args = session.posargs if session.posargs else []
    run_tool(
        session=session,
        tool_arg="ruff",
        outfile=outfile,
        default_args=default_args_show,
        user_args=user_args,
    )
    run_tool(
        session=session,
        tool_arg="ruff",
        outfile=outfile,
        default_args=default_args_stats,
        user_args=user_args,
    )


@nox.session(venv_backend="none")
def black(session: Session) -> None:
    """Run ruff with default and user-provided arguments.

    This function allows running ruff with a combination of default arguments
    and additional arguments provided by the user via the command line.

    Args:
        session (Session): The Nox session object that provides context for
        the linting run.

    """
    # Default ruff arguments (can be overridden)
    default_args = [
        "--check",
        "--diff",
        "--color",
        "."
    ]
    if check_for_tofile(session):
        outfile = "lintresult.black.txt"
    else:
        outfile = None
    user_args = session.posargs if session.posargs else []
    run_tool(
        session=session,
        tool_arg="black",
        outfile=outfile,
        default_args=default_args,
        user_args=user_args,
    )


def extract_whitelist_arg(args: list[str]) -> tuple[list[str], list[str]]:
    """Extract the whitelist and blacklist arguments from the session arguments."""
    if "--track" in args:
        i = args.index("--track")
        track_name_arg = args[i + 1]
        args = args[:i] + args[i + 2:]
    else:
        return [], args
    if ',' in track_name_arg:
        track_names = track_name_arg.split(',')
    else:
        track_names = [track_name_arg]
    return track_names, args


def get_whitelist_paths_for_track(args: list[str]) -> tuple[list[str], list[str]]:
    """Get the list of paths to include or exclude from the test run.

    This function returns a list of paths to include or exclude from the test
    run based on the provided arguments.

    Args:
        args (list[str]): The list of arguments provided to the session.

    Returns:
        tuple[list[str],list[str]]: A list of paths to include or exclude from,
        the test run, and the modified list of arguments.

    """
    # Define a lookup table for track-specific paths
    track_paths = {
        "api_server": [
            "./tests",
            "./src",
            "./workflow_helpers",
        ],
        "sdk": [
            "packages/clara_ai_sdk_api_utils", 
            "packages/clara_ai_sdk_azure",
            "packages/clara_ai_sdk_datamodels",
            "packages/clara_ai_sdk_openai",
            "packages/clara_ai_sdk_security"
        ],
        "rag": [
            "packages/clara_ai_rag_app",
        ],
        "doc_analyzer": [
            "packages/clara_ai_doc_analyzer_app"
        ],
        # "understanding_entity": ["path/to/track2/tests", "path/to/track2/modules"],
    }
    track_names, args = extract_whitelist_arg(args)
    white_list_paths = []
    for track_name in track_names:
        white_list_paths += track_paths[track_name]
    return white_list_paths, args


@nox.session(venv_backend="none")
def test(session: Session) -> None:
    """Run pytest with default and user-provided arguments.

    This function allows running pytest with a combination of default arguments
    and additional arguments provided by the user via the command line.

    Args:
        session (Session): The Nox session object that provides context for
        the test run.

    """
    user_args = session.posargs if session.posargs else []

    # Default pytest arguments (can be overridden)
    default_args = ['-s']
    paths_whitelist, args = get_whitelist_paths_for_track(user_args)
    default_args.extend(paths_whitelist)
    # Allow passing additional arguments via `nox -s test -- arg1 arg2`
    

    # Run pytest with provided arguments
    session.run("pytest", *default_args, *args)
