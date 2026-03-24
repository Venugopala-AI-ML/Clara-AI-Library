import sys
from json import (
    JSONDecodeError,
    JSONDecoder,
    decoder,
    detect_encoding,
    encoder,
    load,
    loads,
    tool,
)
from json import JSONEncoder as OriginalJSONEncoder
from json import dump as dump_orig
from json import dumps as dumps_orig

from beartype.door import infer_hint
from beartype.typing import (
    TYPE_CHECKING,
    Annotated,
    Any,
    Callable,
    Dict,
    Optional,
    Tuple,
    Type,
    Union,
)
from beartype.vale import Is
from fastapi.encoders import jsonable_encoder
from plum import dispatch
from pydantic import BaseModel
from pydantic.dataclasses import is_pydantic_dataclass

if TYPE_CHECKING:
    from _typeshed import SupportsWrite


__all__ = [
    'JSONDecodeError',
    'JSONEncoder',
    'JSONDecoder',
    'tool', 
    'encoder', 
    'decoder',
    'load',
    'loads',
    'detect_encoding',
    'dump',
    'dumps'
]

PydanticDataclassInstance = Annotated[Any, Is[lambda value: is_pydantic_dataclass(infer_hint(value))]]
PydanticDataclass = Annotated[Type, Is[lambda value: is_pydantic_dataclass(value)]]


@dispatch(precedence=(-sys.maxsize - 1))
def default(obj: Any) -> Any:  # noqa: F811
    raise TypeError("Extended Type Support Does Not Support Type: %s" % (infer_hint(obj)))


@dispatch
def default(obj: PydanticDataclassInstance) -> Any:  # noqa: F811
    return jsonable_encoder(obj)


@dispatch
def default(obj: BaseModel) -> Any:  # noqa: F811
    return obj.model_dump(mode='json')


class JSONEncoder(OriginalJSONEncoder):
    def default(self, obj: Any) -> Any:
        try:
            return super().default(obj)
        except TypeError as e:
            try:
                return default(obj)
            except TypeError:
                raise e
        

def dumps(
    obj: Any,
    *,
    skipkeys: bool = False,
    ensure_ascii: bool = True,
    check_circular: bool = True,
    allow_nan: bool = True,
    cls: Optional[Type[JSONEncoder]] = None,
    indent: Optional[Union[int, str]] = None,
    separators: Optional[Tuple[str, str]] = None,
    default: Optional[Callable[[Any], Any]] = None,
    sort_keys: bool = False,
    **kwds: Dict[str, Any]
) -> str:
    if cls is None:
        cls = JSONEncoder
    return dumps_orig(
        obj=obj,
        skipkeys=skipkeys,
        ensure_ascii=ensure_ascii,
        check_circular=check_circular,
        allow_nan=allow_nan,
        cls=cls,
        indent=indent,
        separators=separators,
        default=default,
        sort_keys=sort_keys,
        **kwds
    )


def dump(
    obj: Any,
    fp: 'SupportsWrite[str]',
    *,
    skipkeys: bool = False,
    ensure_ascii: bool = True,
    check_circular: bool = True,
    allow_nan: bool = True,
    cls: Optional[Type[JSONEncoder]] = None,
    indent: Optional[Union[int, str]] = None,
    separators: Optional[Tuple[str, str]] | None = None,
    default: Optional[Callable[[Any], Any]] = None,
    sort_keys: bool = False,
    **kwds: Dict[str, Any]
) -> None:
    if cls is None:
        cls = JSONEncoder
    dump_orig(
        obj=obj,
        fp=fp,
        skipkeys=skipkeys,
        ensure_ascii=ensure_ascii,
        check_circular=check_circular,
        allow_nan=allow_nan,
        cls=cls,
        indent=indent,
        separators=separators,
        default=default,
        sort_keys=sort_keys,
        **kwds
    )
