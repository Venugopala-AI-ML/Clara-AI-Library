from __future__ import annotations

from collections.abc import Mapping

from beartype.typing import TypeAlias, Union

import clara_ai
import clara_ai.datamodels

__all__ = [
    "IncEx",
]

IncEx: TypeAlias = Union[
    set[int], 
    set[str], 
    Mapping[int, Union['clara_ai.datamodels.inc_ex.IncEx', bool]],  # type: ignore
    Mapping[str, Union['clara_ai.datamodels.inc_ex.IncEx', bool]]  # type: ignore
]
