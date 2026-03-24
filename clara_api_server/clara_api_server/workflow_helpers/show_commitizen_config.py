#!/usr/bin/env python3
"""
Print the path of the Commitizen config file and its loaded settings.
"""

import sys

import commitizen.config
from commitizen.config import (
    BaseConfig,  # the correct loader class :contentReference[oaicite:0]{index=0}
)


def main():
    # loads pyproject.toml / .cz.toml / .cz.json / .cz.yaml or defaults
    cfg: BaseConfig = commitizen.config.read_cfg()
    # cfg.config_path is the file it found, or None if using built-in defaults
    print("Commitizen config file:", cfg.path or "<built-in defaults>")

    # cfg.config (a dict) holds your merged settings
    print("\nLoaded settings:")
    for key, val in cfg.settings.items():
        print(f"  {key:20} = {val!r}")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("Error loading Commitizen config:", e, file=sys.stderr)
        sys.exit(1)
