import subprocess
from collections import deque
from pathlib import Path
from typing import Iterable

import click
import networkx as nx
import rich
import rich.pretty
import toml


def rebuild_lockfile(project_path: Path) -> None:
    """Rebuild the lockfile for a project."""
    lockfile = project_path / "pdm.lock"
    if lockfile.exists():
        lockfile.unlink()
    subprocess.run(["pdm", "lock", "-G", ":all"], cwd=project_path)


def get_local_deps(deps: Iterable[str]) -> set[str]:
    """Get local dependencies."""
    local_deps = set()
    for item in deps:
        if '@' in item:
            name, path = item.split(' @ ')
            local_deps.add((name, path))
        elif item.startswith("-e "):
            txt_slice = item[3:]
            path, name = txt_slice.split("#egg=")
            local_deps.add((name, path))
    return local_deps


def generate_project_deps(project_paths: list[Path]) -> dict[str, set[str]]:
    """Generate project dependencies."""
    project_dependencies = {}
    for project_path in project_paths:
        pyproject_path = project_path / "pyproject.toml"
        pyproject = toml.load(pyproject_path)
        # rich.pretty.pprint(pyproject)
        project_name = pyproject["project"]["name"]
        std_deps = pyproject["project"]["dependencies"]
        std_local_deps = get_local_deps(std_deps)
        local_dev_deps = set()
        try:
            dev_dep_groups = pyproject["tool"]["pdm"]["dev-dependencies"]        
            for _, dev_dep_group in dev_dep_groups.items():
                local_deps = get_local_deps(dev_dep_group)
                local_dev_deps.update(local_deps)
        except KeyError:
            ...
        local_group_deps = set()
        try:
            dep_groups = pyproject["dependency-groups"]
            for _, dep_group in dep_groups.items():
                local_deps = get_local_deps(dep_group)
                local_group_deps.update(local_deps)
        except KeyError:
            ...
        project_dependencies[project_name] = (
            std_local_deps | local_dev_deps | local_group_deps
        )
    return project_dependencies


def sort_projects_by_dependencies(project_paths: list[Path]) -> list[Path]:
    """Sort projects by dependencies."""
    proj_name_to_path = {}
    for path in project_paths:
        pyproject_path = path / "pyproject.toml"
        pyproject = toml.load(pyproject_path)
        project_name = pyproject["project"]["name"]
        proj_name_to_path[project_name] = path
    project_dependencies = generate_project_deps(project_paths)
    # rich.pretty.pprint(project_dependencies)

    dependency_graph = nx.DiGraph()
    
    # Add nodes and edges
    for project_name, dependencies in project_dependencies.items():
        dependency_graph.add_node(project_name)  # Add the project as a node
        for dep_name, _ in dependencies:
            dependency_graph.add_edge(dep_name, project_name)  # Add an edge for each dependency
    # from networkx.drawing.nx_pydot import to_pydot
    # print(to_pydot(dependency_graph).to_string())

    # Perform topological sort
    try:
        sorted_project_names = list(nx.topological_sort(dependency_graph))
    except nx.NetworkXUnfeasible:
        raise RuntimeError("Circular dependency detected in the project dependencies!")

    # rich.pretty.pprint(sorted_project_names)

    return [proj_name_to_path[name] for name in sorted_project_names]
    

def collect_projects(packages_path: Path) -> list[Path]:
    """Collect all projects in the repository."""
    project_paths = []
    for package_path in packages_path.iterdir():
        if package_path.is_dir():
            pyproject_path = package_path / "pyproject.toml"
            if pyproject_path.exists():
                project_paths.append(package_path)
    return project_paths


@click.command()
def main() -> None:
    """Rebuild lockfiles for all projects in the repository."""
    base_path = Path(__file__).parent.parent
    project_paths = deque()
    project_paths.append(base_path)
    packages_dir = base_path / "packages"
    projects = [base_path] + collect_projects(packages_dir)
    sorted_paths = sort_projects_by_dependencies(projects)
    # rich.pretty.pprint(sorted_paths)
    for path in sorted_paths:
        rebuild_lockfile(path)
        rich.print(f"[green]Rebuilt lockfile for {path}[/]")

if __name__ == "__main__":
    main()
