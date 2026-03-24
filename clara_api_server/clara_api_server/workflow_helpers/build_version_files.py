import re
import sys
from pathlib import Path
from typing import List

import click
import toml

from clara_api_server.workflow_helpers.package_logic import (
    collect_package_paths,
    collect_package_versions,
)

import_line_pattern = re.compile(
    r"^(from [.]__version import __version__)\s*$"
)


def get_includes(package_path: Path) -> List[Path]:
    """Get the paths to the __init__.py files in the package."""
    excluded_names = {
        '__pycache__',
        'tests',
        'test',
        'dist',
        'build',
        'docs',
        'docs_build',
        '.pdm-build'
    }
    namespace_dirs = {
        'clara_ai',
        'clara_api_deployments',
        'src'
    }
    print(f"Getting includes for package: {package_path.resolve()}")
    toml_file = package_path / 'pyproject.toml'
    if not (
        toml_file.exists() and toml_file.is_file()
    ):
        print(
            f"pyproject.toml file not found in {package_path}"
        )
        return []
    
    with toml_file.open('r') as file:
        pyproject_data = toml.load(file)
        package_name = pyproject_data['project']['name']
        includes: List[Path]
        failover = False
        try:
            includes = []
            #tool.hatch.build.targets.wheel
            includes_from_toml = (
                pyproject_data['tool']['hatch']['build']['targets']['wheel']['packages']
            )
            print("Using includes from tool.hatch.build.targets.wheel")
            print("Includes from toml: ", includes_from_toml)
            for include in includes_from_toml:
                test_subdir: Path = package_path / include
                if include in namespace_dirs:
                    for package_subdir in test_subdir.iterdir():
                        if package_subdir.name in excluded_names:
                            continue
                        if (
                            package_subdir.is_dir()
                            and 
                            (package_subdir / '__init__.py').exists()
                        ):
                            includes.append(package_subdir)
                else:
                    includes.append(test_subdir)
        except KeyError:
            print(f"Package {package_name} does not have a build.include key in pyproject.toml.")
            failover = True
        if failover:
            failover = False
            try:
                where_list = (
                    pyproject_data['tool']['setuptools']['packages']['find']['where']
                )
                print("Using includes from tool.setuptools.packages.find.where")
                includes = []
                for where_item in where_list:
                    package_find_path: Path = package_path / where_item
                for sub_path in package_find_path.iterdir():
                    if sub_path.name in excluded_names:
                        continue
                    if sub_path.is_dir() and sub_path.name != '__pycache__':
                        includes.append(sub_path)
            except KeyError:
                print(f"Package {package_name} does not have a setuptools.find.key in pyproject.toml.")
                failover = True
        if failover:
            print("Searching subdirs as includes")
            includes = []
            for sub_path in package_path.iterdir():
                if sub_path in excluded_names:
                    continue
                if sub_path.is_dir() and sub_path.name != '__pycache__':
                    includes.append(sub_path)
    results = []
    for include_path in includes:        
        results.append(
            include_path.absolute()
        )
    result_str = '\n\t'.join([str(x) for x in results])
    print(f"Includes found: \n\t{result_str}")
    return results


def get_version_file_paths(package_path: Path) -> List[Path]:
    """Get the paths to the __version.py files in the package."""
    includes = get_includes(package_path)
    results = []
    for include_path in includes:        
        results.append(
            include_path.absolute() / '__version.py'
        )
    return results


def build_package(
        package_path: Path,
        version: str
    ) -> None:
    """Build the project in the given path."""
    import os
    dry_run = bool(int(os.environ.get('VERSION_FILE_DRY_RUN', '0')))
    version_paths = get_version_file_paths(package_path)
    for version_path in version_paths:
        initpy_file = version_path.parent / '__init__.py'
        if not initpy_file.exists():
            file_lines: List[str] = [""]
        else:
            with initpy_file.open('r') as file:
                file_lines = file.readlines()
        i = 0
        location_index = None
        for line in file_lines:
            if import_line_pattern.match(line):
                location_index = i
                break
            i += 1
        if location_index is not None:
            file_lines[i] = "from .__version import __version__"
        else:
            file_lines.insert(
                0,
                "from .__version import __version__"
            )
        
        print(f"Writing to {initpy_file.resolve()}...")
        if not dry_run:
            with initpy_file.open('w') as file:
                content = "\n".join(file_lines)
                if content[-1] != '\n':
                    final_char = "\n"
                else:
                    final_char = ""
                file.write(f"{content}{final_char}")

        print(f"Writing to {version_path.resolve()}...")
        if not dry_run:
            with version_path.open('w') as file:
                content = f"__version__ = '{version}'\n"
                file.write(content)


def build_packages(
        packages: list[Path],
        package_versions: dict[str, str],
    ) -> None:
    """Build all packages in the project."""
    for i in range(len(packages)):
        package = packages[i]
        version = package_versions[package.name]
        print(
            "\nBuilding version file for package "
            f"located at path: {package.resolve()}"
        )
        build_package(
            package_path=package,
            version=version
        )


@click.command()
@click.option(
    '--project-path', 
    type=click.Path(
        exists=True, 
        file_okay=False, 
        dir_okay=True
    ), 
    default='.', 
    help='The path to the root project to build.'
)
@click.option("--dry-run", is_flag=True, help="Do not build the files, just print the paths.")
def main(project_path: click.Path, dry_run: bool) -> None:
    """Build all packages in the project."""
    print("Building packages...")
    if dry_run:
        import os
        os.environ['VERSION_FILE_DRY_RUN'] = '1'
    root_package = Path(str(project_path))
    
    packages_to_build = collect_package_paths(root_package)
    package_versions = collect_package_versions(packages_to_build)
    joined_str = '\n'.join(f"{k}: {v}" for k, v in package_versions.items())
    print(f"Package Versions:\n{joined_str}")
    build_packages(
        packages=packages_to_build,
        package_versions=package_versions
    )
    print("Done building package version files.")
    sys.stderr.flush()
    sys.stdout.flush()


if __name__ == "__main__":
    main()
