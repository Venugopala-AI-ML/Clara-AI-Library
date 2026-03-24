import importlib
import inspect
import pkgutil
import sys
from pathlib import Path
from types import ModuleType

import ray
import ray.serve
from beartype.door import is_bearable
from beartype.typing import List, Tuple
from tqdm import tqdm

from clara_ai.api_utils.logging.ray_log_handler import RayLogHandler

logger, log_handler = RayLogHandler.get_handled_logger(fallback_name=__name__)


def collect_package_modules() -> List[Tuple[ModuleType, ModuleType]]:
    """Collect discoverable package modules.

    Collect and import modules from the `clara_api_deployments` package
    located in the directories listed in `sys.path`. It identifies packages
    containing a submodule named `app` and returns a list of tuples, where
    each tuple contains the main module and its `app` submodule.

    Returns:
        List[Tuple[ModuleType, ModuleType]]: A list of tuples, where each tuple
        contains a module and its `app` submodule.

    Raises:
        ImportError: If a module or its `app` submodule cannot be imported.

    """
    importable_items = []
    logger.info("Collecting list of local packages")
    for path in tqdm(sys.path, desc="Searching for packages", unit="package"):
        package_path = Path(path)
        if package_path.exists() and package_path.is_dir():
            clara_api_deployments_path = package_path / "clara_api_deployments"
            if (not clara_api_deployments_path.exists()) or (
                not clara_api_deployments_path.is_dir()
            ):
                continue
            logger.info(
                "Found clara_api_deployments package "
                f"at {clara_api_deployments_path}"
                )
            for module_info in pkgutil.iter_modules(
                [str(clara_api_deployments_path)], "clara_api_deployments."
            ):
                logger.info(f"Found module with name: {module_info.name}")
                if module_info.ispkg:
                    try:
                        mod = importlib.import_module(module_info.name)
                    except ImportError as e:
                        logger.exception(
                            f"Error importing {module_info.name}. Skipping it",
                            exc_info=e,
                        )
                        continue
                    try:
                        app_submod_module_path = ".".join(
                            [
                                module_info.name, 
                                "app"
                            ]
                        )
                        app_submodule = importlib.import_module(
                            app_submod_module_path
                        )
                    except ImportError as e:
                        logger.exception(
                            f"Error importing {app_submod_module_path}. "
                            "This package does not contain discoverable ray "
                            "serve deployments. Skipping it",
                            exc_info=e,
                        )
                        continue
                    importable_items.append((mod, app_submodule))
                else:
                    logger.info(
                        f"Skipping {module_info.name} as it is not a package. "
                        "Review why it is present in this location. Only "
                        "packages should be there"
                    )
    return importable_items


def collect_ray_serve_applications(
    app_submodule: ModuleType,
) -> List[Tuple[ray.serve.Application, str, str]]:
    """Collect Ray Serve applications from a module."""
    logger.info(
        "Collecting deployable apps from local "
        f"package: {app_submodule.__name__}" 
    )
    discovered_app_classes = []
    members = inspect.getmembers(app_submodule)
    for name, value in members:
        if is_bearable(value, Tuple[ray.serve.Application, str]):
            app_obj, prefix_path = value
            # print(f"{name} is a ray serve Application Object")
            discovered_app_classes.append((app_obj, name, prefix_path))
    return discovered_app_classes
