import shutil
import subprocess
import sys
import warnings
from pathlib import Path
from typing import Optional

import click
import toml


def clean_existing_build_artifacts(project_path: Path):
    """Clean the existing build artifacts in the project."""
    extensions = {".whl", ".tar.gz"}
    paths_to_clean = [
        project_path,
        project_path / "wheels",
        project_path / "sdists",
    ]
    for artifact_path in paths_to_clean:
        if not artifact_path.exists():
            continue
        for sub_path in artifact_path.iterdir():
            if (
                sub_path.is_file()
                and sub_path.suffix == ".whl"
                or (
                    sub_path.suffix == ".gz"
                    and sub_path.suffixes[-2] == ".tar"
                )
            ):
                sub_path.unlink(missing_ok=True)


def build_project(
    project_path: Path,
    mode: str = "both",
    move_artifacts_to: Optional[Path] = None,
    # clean_build_dir: bool = False
):
    """Build the project in the given path."""
    command = ["uv", "build", "--all-packages", "--native-tls"]
    # if not clean_build_dir:
    #     command.append('--no-clean')
    whl_command = command + ["--wheel"]
    sdist_command = command + ["--sdist"]
    if move_artifacts_to is not None:
        if not move_artifacts_to.is_dir():
            warnings.warn(
                f"Path {move_artifacts_to} is not a directory. Skipping moving artifacts."
            )
            return
        whl_command.extend(["-o", str(move_artifacts_to / "wheels")])
        sdist_command.extend(["-o", str(move_artifacts_to / "sdists")])
    if mode in {"wheel", "both"}:
        print(
            f'Executing Command: {" ".join(whl_command)} in working dir: {project_path}'
        )
        subprocess.run(whl_command, cwd=project_path)
    if mode in {"sdist", "both"}:
        print(
            f'Executing Command: {" ".join(sdist_command)} in working dir: {project_path}'
        )
        subprocess.run(sdist_command, cwd=project_path)


def collect_package_paths(root_package: Path) -> list[Path]:
    """Collect all packages in the project."""
    packages_to_build = [root_package]
    packages_dir = root_package / "packages"
    for sub_path in packages_dir.iterdir():
        project_toml = sub_path / "pyproject.toml"
        if sub_path.is_dir() and project_toml.exists():
            packages_to_build.append(sub_path)
    return packages_to_build


def collect_package_versions(packages: list[Path]) -> dict[str, str]:
    """Collect the versions of all packages in the project."""
    package_versions = {}
    for package in packages:
        project_toml = package / "pyproject.toml"
        with project_toml.open("r") as file:
            pyproject_data = toml.load(file)
            package_versions[package.name] = pyproject_data["project"][
                "version"
            ]
    return package_versions


def build_packages(
    packages: list[Path],
    move_artifacts_to: Optional[Path] = None,
    mode: str = "both",
    # clean_each_project: bool = False
):
    """Build all packages in the project."""
    for package in packages:
        print(f"Building package located at path: {package.resolve()}")
        build_project(
            project_path=package,
            move_artifacts_to=move_artifacts_to,
            mode=mode,
            # clean_build_dir=clean_each_project
        )


def create_toml_backups(packages: list[Path]):
    """Create backups of the pyproject.toml files in the project."""
    for package in packages:
        project_toml = package / "pyproject.toml"
        backup_toml = package / "pyproject.toml.bak"
        shutil.copy2(project_toml, backup_toml)


def restore_toml_backups(packages: list[Path]):
    """Restore backups of the pyproject.toml files in the project."""
    for package in packages:
        project_toml = package / "pyproject.toml"
        backup_toml = package / "pyproject.toml.bak"
        shutil.copy2(backup_toml, project_toml)


def remove_toml_backups(packages: list[Path]):
    """Remove backups of the pyproject.toml files in the project."""
    for package in packages:
        backup_toml = package / "pyproject.toml.bak"
        backup_toml.unlink(missing_ok=True)


def edit_local_dependencies(
    packages: list[Path], package_versions: dict[str, str]
):
    """Edit the local dependencies in the pyproject.toml files in the project."""
    import rich
    import rich.pretty

    rich.pretty.install()
    for package in packages:
        project_toml = package / "pyproject.toml"
        with project_toml.open("r") as file:
            pyproject_data = toml.load(file)
        # project_name = pyproject_data['project']['name']
        project_deps = pyproject_data["project"]["dependencies"]
        replacements = dict()
        i = 0
        for prj_dep in project_deps:
            prj_i = i
            i += 1
            if "@" in prj_dep or "file://" in prj_dep:
                dep_name = prj_dep.split("@")[0].strip()
                dep_dir_name = dep_name.replace("-", "_")
                if dep_dir_name not in package_versions:
                    warnings.warn(
                        f"Dependency {dep_name} not found in package versions. Skipping."
                    )
                    continue
                new_dep = f"{dep_name}=={package_versions[dep_dir_name]}"
                replacements[prj_i] = prj_dep, new_dep
        for replacement_i in replacements:
            print(
                f"Replacing {replacements[replacement_i][0]} with {replacements[replacement_i][1]}"
            )
            pyproject_data["project"]["dependencies"][replacement_i] = (
                replacements[replacement_i][1]
            )
        with project_toml.open("w") as file:
            toml.dump(pyproject_data, file)


@click.command()
@click.option(
    "--project-path",
    type=click.Path(exists=True, file_okay=False, dir_okay=True),
    default="clara_api_server",
    help="The path to the root project to build.",
)
@click.option(
    "--move-artifacts-to",
    type=click.Path(exists=False, file_okay=False, dir_okay=True),
    default=None,
    help="The path to move the artifacts to after building.",
)
@click.option(
    "--mode",
    type=click.Choice(["both", "wheel", "sdist"]),
    default="both",
    help="The type of artifacts to build.",
)
def main(
    project_path: click.Path,
    move_artifacts_to: Optional[click.Path],
    mode: str,
) -> None:
    """Build all packages in the project."""
    print("Building packages...")
    root_package = Path(str(project_path))
    artifact_location = (
        Path(str(move_artifacts_to)) if move_artifacts_to is not None else None
    )
    if artifact_location is not None:
        artifact_location = artifact_location.resolve()
        if artifact_location.exists() and not artifact_location.is_dir():
            raise ValueError(f"Path {artifact_location} is not a directory.")
        elif not artifact_location.exists():
            artifact_location.mkdir(parents=True)
            (artifact_location / "wheels").mkdir(parents=True)
            (artifact_location / "sdists").mkdir(parents=True)
        else:
            clean_existing_build_artifacts(artifact_location)
        # clean_each_project = False
    # else:
    # clean_each_project = True
    packages_to_build = collect_package_paths(root_package)
    package_versions = collect_package_versions(packages_to_build)
    joined_str = "\n".join(f"{k}: {v}" for k, v in package_versions.items())
    print(f"Package Versions:\n{joined_str}")
    create_toml_backups(packages_to_build)
    edit_local_dependencies(packages_to_build, package_versions)
    build_packages(
        packages=packages_to_build,
        move_artifacts_to=artifact_location,
        mode=mode,
        # clean_each_project=clean_each_project
    )
    restore_toml_backups(packages_to_build)
    remove_toml_backups(packages_to_build)
    print("Done building packages.")
    sys.stderr.flush()
    sys.stdout.flush()


if __name__ == "__main__":
    main()
