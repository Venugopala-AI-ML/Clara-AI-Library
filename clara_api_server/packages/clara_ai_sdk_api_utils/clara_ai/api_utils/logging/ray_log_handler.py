import logging
from enum import StrEnum
from io import StringIO
from logging import Logger, LogRecord

import ray
import ray._private.worker as ray_worker
from beartype.typing import Optional, Tuple
from ray.actor import ActorHandle
from ray.exceptions import RayActorError
from ray.runtime_context import RuntimeContext, get_runtime_context
from ray.serve import get_replica_context
from ray.serve.context import ReplicaContext
from ray.serve.exceptions import RayServeException
from rich.logging import RichHandler

from clara_ai.api_utils.logging.app_logging import (
    LoggerType,
    create_appropriate_console,
    get_logger,
    logger_exists,
)
from clara_ai.api_utils.logging.log_aggregator import (
    get_or_create_log_aggregator,
)

__all__ = ["RayLogHandler"]


class RayProcessType(StrEnum):
    """RayProcessType is an enumeration that represents different types of Ray processes.

    Attributes:
        WORKER (str): Represents a worker process in Ray.
        ACTOR (str): Represents an actor process in Ray.
        SERVE_DEPLOYMENT (str): Represents a serve deployment process in Ray.
        DRIVER (str): Represents a driver process in Ray.
        UNKNOWN (str): Represents an unknown process type in Ray.

    Methods:
        classify_process() -> RayProcessType:
            Classifies the current Ray process type based on the runtime context.
        generate_logger_name() -> Optional[str]:
            Generates a logger name based on the Ray process type. Returns None if the process type is UNKNOWN.

    """

    WORKER = "worker"
    ACTOR = "actor"
    SERVE_DEPLOYMENT = "serve_deployment"
    DRIVER = "driver"
    UNKNOWN = "unknown"

    @classmethod
    def classify_process(cls) -> "RayProcessType":
        """Classify the current Ray process type.

        This method determines the type of the current Ray process by checking the
        context of the Ray serve and runtime. It returns one of the predefined
        process types: SERVE_DEPLOYMENT, ACTOR, WORKER, DRIVER, or UNKNOWN.

        Returns:
            RayProcessType: The type of the current Ray process.

        """
        script_mode: int = ray_worker.SCRIPT_MODE
        worker_mode: int = ray_worker.WORKER_MODE
        ray_context: RuntimeContext = get_runtime_context()
        current_mode: Optional[int] = ray_context.worker.mode
        if current_mode == worker_mode:
            try:
                ray_serve_context: Optional[ReplicaContext] = (
                    get_replica_context()
                )
            except RayServeException:
                ray_serve_context: Optional[ReplicaContext] = None
            if ray_serve_context is not None:
                return cls.SERVE_DEPLOYMENT
            try:
                if ray_context.get_actor_id() is not None:
                    return cls.ACTOR
            except AssertionError:
                pass
            try:
                if ray_context.get_task_id() is not None:
                    return cls.WORKER
            except AssertionError:
                pass
        elif current_mode == script_mode:
            try:
                if ray_context.get_job_id() is not None:
                    return cls.DRIVER
            except AssertionError:
                pass
        elif current_mode is None:
            return cls.UNKNOWN
        else:
            unsupported_modes = {
                ray_worker.LOCAL_MODE: "LOCAL_MODE",
                ray_worker.SPILL_WORKER_MODE: "SPILL_WORKER_MODE",
                ray_worker.RESTORE_WORKER_MODE: "RESTORE_WORKER_MODE",
            }
            mode_str = unsupported_modes.get(current_mode, str(current_mode))
            raise ValueError(f"Unsupported mode: {mode_str}")

    def generate_logger_name(self) -> Optional[str]:
        """Generate a logger name based on the Ray process type.

        Returns:
            Optional[str]: The generated logger name or None if the process type is unknown.

        Raises:
            ValueError: If the process type is not recognized.

        Notes:
            - For RayProcessType.UNKNOWN, the function returns None.
            - For RayProcessType.SERVE_DEPLOYMENT, the logger name is generated using the deployment name and replica tag.
            - For RayProcessType.ACTOR, the logger name is generated using the actor name and actor ID.
            - For RayProcessType.WORKER, the logger name is generated using the worker ID.
            - For RayProcessType.DRIVER, the logger name is generated using the job ID.

        """
        if self == RayProcessType.UNKNOWN:
            return None  # this needs to find its name from some other source
        ray_context: RuntimeContext = get_runtime_context()
        if self == RayProcessType.SERVE_DEPLOYMENT:
            ray_replica_context: ReplicaContext = get_replica_context()
            deployment_name = (
                ray_replica_context.deployment
                if ray_replica_context.deployment
                else "unknown"
            )
            replica_tag = (
                ray_replica_context.replica_tag
                if ray_replica_context.replica_tag
                else "unknown"
            )
            return f"ray.{self.value}.{deployment_name}.{replica_tag}"
        if self == RayProcessType.ACTOR:
            return f"ray.actor.{ray_context.get_actor_name()}.{ray_context.get_actor_id()}"
        if self == RayProcessType.WORKER:
            return f"ray.worker.{ray_context.get_worker_id()}"
        if self == RayProcessType.DRIVER:
            # Use the process ID to help identify the driver process.
            return f"ray.driver.{ray_context.get_job_id()}"
        raise ValueError(f"Could not find identifier for {self}")


def _get_autonamed_logger_from_ray_env_for_handling(
    fallback_name: str, log_level: int = logging.INFO
) -> Tuple[LoggerType, bool]:
    """Get a logger with an automatically generated name based on the Ray environment.

    This function attempts to classify the current Ray process and generate a logger name
    accordingly. If it fails to generate a name, it falls back to the provided fallback name.

    Args:
        fallback_name (str): The fallback name for the logger if the automatic name generation fails.
        log_level (int, optional): The logging level. Defaults to logging.INFO.

    Returns:
        Tuple[LoggerType, bool]: A tuple containing the configured logger instance and a boolean
        indicating whether the logger was newly created (True) or already existed (False).

    """
    if ray.is_initialized():
        process_class = RayProcessType.classify_process()
        logger_name = process_class.generate_logger_name()
    else:
        logger_name = None
    if logger_name is None:
        logger_name = fallback_name
    if logger_exists(logger_name=logger_name):
        old_logger = logging.getLogger(name=logger_name)
        return old_logger, False
    else:
        new_logger = logging.getLogger(name=logger_name)
        new_logger.propagate = False
        new_logger.handlers.clear()
        return new_logger, True


class RayLogHandler(logging.Handler):
    """Logging handler to send logs to a Ray actor."""

    def __init__(self, log_aggregator: ActorHandle) -> None:
        """Initialize the RayLogHandler."""
        super().__init__()
        self._log_aggregator: ActorHandle = log_aggregator

    @property
    def log_aggregator(self) -> ActorHandle:
        """Get the log aggregator actor."""
        try:
            if self._log_aggregator is None:
                self._log_aggregator = get_or_create_log_aggregator()
            else:
                ray.get(self._log_aggregator.ping.remote())
        except RayActorError:
            self._log_aggregator = get_or_create_log_aggregator()
        except ValueError:
            self._log_aggregator = get_or_create_log_aggregator()
        return self._log_aggregator

    def render_with_rich_handler(self, log: LogRecord) -> str:
        """Render a log record using a RichHandler."""
        import copy
        console = create_appropriate_console(use_stringio=True)
        output_buffer: StringIO = console.file
        logger = get_logger(
            logger_name="LogTransformer",
            log_level=logging.INFO,
            use_rich_logging=True,
            create_temporary=True,
            console=console,
        )
        # print(f'transforming: {log}')
        logger.handle(log)
        result = output_buffer.getvalue()
        # print(f"transformed log: {result}")
        return copy.deepcopy(result)

    def emit(self, record: LogRecord) -> None:
        """Send a log record to the log aggregator."""
        try:
            rendered_log = self.render_with_rich_handler(record)
            self.log_aggregator.add_log.remote(rendered_log)
        except Exception:
            self.handleError(record)

    @classmethod
    def get_handled_logger(
        cls, fallback_name: str, log_level: int = logging.INFO
    ) -> "Tuple[Logger, Optional[RayLogHandler]]":
        """Get a logger that uses the RayLogHandler."""

        def create_driver_logger(
            ptype: RayProcessType.DRIVER,
        ) -> Tuple[LoggerType, Optional[RayLogHandler]]:
            import os

            name = ptype[0].upper() + ptype[1:].lower()
            return (
                get_logger(
                    logger_name=f"{name}Process",
                    log_level=logging.INFO,
                    # environment=os.environ["ENVIRONMENT"],
                ),
                None,
            )

        def create_worker_logger() -> (
            Tuple[LoggerType, Optional[RayLogHandler]]
        ):
            logger, is_new = _get_autonamed_logger_from_ray_env_for_handling(
                fallback_name=fallback_name, log_level=log_level
            )
            # if it isn't new, it's already been configured with a handler
            if is_new:
                log_aggregator: ActorHandle = get_or_create_log_aggregator()
                handler: RayLogHandler = cls(log_aggregator=log_aggregator)
                logger.addHandler(hdlr=handler)
            else:
                handler = None
                for hdlr in logger.handlers:
                    if isinstance(hdlr, cls):
                        handler = hdlr
                        break
                if handler is None:
                    log_aggregator: ActorHandle = (
                        get_or_create_log_aggregator()
                    )
                    handler: RayLogHandler = cls(log_aggregator=log_aggregator)
                    logger.addHandler(hdlr=handler)
            return (logger, handler)

        if ray.is_initialized():
            proc_type = RayProcessType.classify_process()
            if proc_type in {RayProcessType.UNKNOWN, RayProcessType.DRIVER}:
                print("Creating a driver logger "
                    f"for fallback_name: {fallback_name}, "
                    f"of process type: {proc_type}")
                return create_driver_logger(ptype=proc_type)
            else:
                print("Creating a worker logger "
                    f"for fallback_name: {fallback_name}")
                return create_worker_logger()
        else:
            print("Ray is not initialized yet. Creating a driver logger "
                  f"for fallback_name: {fallback_name}")
            return create_driver_logger(ptype=RayProcessType.DRIVER)
