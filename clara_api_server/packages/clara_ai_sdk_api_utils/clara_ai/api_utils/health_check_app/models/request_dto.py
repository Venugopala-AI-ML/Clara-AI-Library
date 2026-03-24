from pydantic.dataclasses import dataclass


@dataclass
class HealthCheckDTO:
    test_with_remote_worker: bool = False
