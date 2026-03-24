from pathlib import Path

import toml


def collect_package_paths(root_package: Path) -> list[Path]:
    """Collect all packages in the project."""
    packages_to_build = [root_package]
    packages_dir = root_package / 'packages'
    for sub_path in packages_dir.iterdir():
        project_toml = sub_path / 'pyproject.toml'
        if sub_path.is_dir() and project_toml.exists():
            packages_to_build.append(sub_path)
    return packages_to_build


def collect_package_versions(packages: list[Path]) -> dict[str, str]:
    """Collect the versions of all packages in the project."""
    package_versions = {}
    for package in packages:
        project_toml = package / 'pyproject.toml'
        with project_toml.open('r') as file:
            pyproject_data = toml.load(file)
            package_versions[package.name] = pyproject_data['project']['version']
    return package_versions