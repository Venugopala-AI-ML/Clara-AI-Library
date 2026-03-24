import os
import subprocess
from pathlib import Path

import click


@click.command()
def main() -> None:
    """Launch Jupyter Notebook."""
    initial_wd = Path('.').absolute()
    new_wd = initial_wd
    while not (new_wd / "clara_api_server").exists():
        new_wd = new_wd.parent
    os.chdir(new_wd / "notebooks")
    subprocess.run(["jupyter", "lab"], check=True)


if __name__ == "__main__":
    main()