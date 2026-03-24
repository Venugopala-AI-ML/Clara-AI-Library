"""This module provides various utility functions for batching items based on different criteria such as token count, character count, JSON size in megabytes, and item count.

Important Classes:
- None

Important Functions:
- get_json_byte_count: Calculate the byte size of a JSON-serializable object.
- batch_using_func: General-purpose batching function using a custom function to determine item size.
- batch_by_token_count: Batch items based on token count.
- batch_by_character_count: Batch items based on character count.
- batch_by_json_mb: Batch items based on their JSON size in megabytes.
- batch_by_item_count: Batch items based on item count.
- batch_by_json_mb_and_item_count: Batch items based on both JSON size in megabytes and item count.

Example Usage:
    from clara_ai.api_utils.batching import batch_by_token_count

    items = ["item1", "item2", "item3"]
    batched_items = batch_by_token_count(iterable=items, size=100)
"""

import json
from itertools import islice

import binpacking
from beartype.typing import (
    Any,
    Callable,
    Iterable,
    Iterator,
    Optional,
    TypeVar,
    Union,
)

try:
    from pydantic import BaseModel

    pydantic_imported = True
except ImportError:
    BaseModel = object
    pydantic_imported = False

from clara_ai.api_utils.tokenizer_utils import token_counters

KEY_T = TypeVar("KEY_T")
ITEM_T = TypeVar("ITEM_T")
BatchItemType = Union[dict[Any, Any], ITEM_T]


def get_json_byte_count(obj: object) -> float:
    """Calculate the byte size of a JSON-serializable object.

    Parameters
    ----------
        obj (object): The object to be serialized to JSON and measured.

    Returns
    -------
        float: The size of the JSON-serialized object in megabytes.

    Example Usage:
        size_in_mb = get_json_byte_count({"key": "value"})

    """
    if pydantic_imported and isinstance(obj, BaseModel):
        # model_dump(mode='json') returns a dict, so instead use model_dump_json()
        s = obj.model_dump_json()
    else:
        # Non-pydantic object, just use json.dumps
        s = json.dumps(obj)
    b = s.encode("utf-8")
    count = len(b)
    byte_per_mb = 1024.0**2
    return count / byte_per_mb


def _prep_batching_input(
    func: Callable[[ITEM_T], int],
    iterable: Iterable[BatchItemType],
    use_key: Optional[KEY_T] = None,
) -> list[tuple[int, BatchItemType]]:
    """Prepare input for batching by applying a function to each item in the iterable.

    Parameters
    ----------
        func (Callable[[ITEM_T], int]): Function to apply to each item.
        iterable (Iterable[BatchItemType]): Iterable of items to be batched.
        use_key (Optional[KEY_T]): Optional key to access item attributes.

    Returns
    -------
        list[tuple[int, BatchItemType]]: List of tuples containing the function result and the original item.

    Example Usage:
        prepared_input = _prep_batching_input(len, ["item1", "item2"])

    """
    result = []
    for item in iterable:
        if use_key is not None:
            func_arg = item[use_key]
        else:
            func_arg = item
        result.append((func(func_arg), item))
    return result


def _extract_batching_output_from_tuple_form(
    items: list[list[tuple[int, BatchItemType]]],
) -> list[list[BatchItemType]]:
    """Extract the original items from the tuple form used in batching.

    Parameters
    ----------
        items (list[list[tuple[int, BatchItemType]]]): List of lists of tuples containing function results and original items.

    Returns
    -------
        list[list[BatchItemType]]: List of lists containing the original items.

    Example Usage:
        extracted_items = _extract_batching_output_from_tuple_form([[(1, "item1")], [(2, "item2")]])

    """
    return [[x[1] for x in inner_list] for inner_list in items]


def assemble_batches(
    iterable: Iterable[tuple[int, BatchItemType]],
    max_volume: Union[int, float],
) -> list[list[BatchItemType]]:
    """Assemble batches from an iterable of items with their sizes.

    Parameters
    ----------
        iterable (Iterable[tuple[int, BatchItemType]]): Iterable of tuples containing item sizes and items.
        max_volume (Union[int, float]): Maximum volume for each batch.

    Returns
    -------
        list[list[BatchItemType]]: List of batches, each containing items.

    Example Usage:
        batches = assemble_batches([(1, "item1"), (2, "item2")], max_volume=3)

    """
    batches = binpacking.to_constant_volume(
        d=iterable, V_max=max_volume, weight_pos=0
    )
    return _extract_batching_output_from_tuple_form(batches)


def batch_using_func(
    func: Callable[[ITEM_T], int],
    iterable: Iterable[Union[ITEM_T, dict[Any, Any]]],
    size: Union[int, float],
    use_key: Optional[KEY_T] = None,
) -> list[list[BatchItemType]]:
    """Batch items using a custom function to determine item size.

    Parameters
    ----------
        func (Callable[[ITEM_T], int]): Function to determine the size of each item.
        iterable (Iterable[Union[ITEM_T, dict[Any, Any]]]): Iterable of items to be batched.
        size (Union[int, float]): Maximum size for each batch.
        use_key (Optional[KEY_T]): Optional key to access item attributes.

    Returns
    -------
        list[list[BatchItemType]]: List of batches, each containing items.

    Example Usage:
        batched_items = batch_using_func(len, ["item1", "item2"], size=5)

    """
    batching_input = _prep_batching_input(
        func=func, iterable=iterable, use_key=use_key
    )
    return assemble_batches(batching_input, max_volume=size)


def batch_by_token_count(
    iterable: Iterable[BatchItemType[str]],
    size: int,
    token_model: str,
    use_key: Optional[str] = None,
) -> list[list[BatchItemType[str]]]:
    """Batch items based on token count.

    Parameters
    ----------
        iterable (Iterable[BatchItemType[str]]): Iterable of items to be batched.
        size (int): Maximum token count for each batch.
        use_key (Optional[str]): Optional key to access item attributes.
        token_model (str): Token model to use for counting tokens.

    Returns
    -------
        list[list[BatchItemType[str]]]: List of batches, each containing items.

    Example Usage:
        batched_items = batch_by_token_count(["item1", "item2"], size=100)

    """
    token_ctr = token_counters[token_model]
    return batch_using_func(
        func=token_ctr.count_tokens,
        iterable=iterable,
        use_key=use_key,
        size=size,
    )


def batch_by_character_count(
    iterable: Iterable[BatchItemType[str]],
    size: int,
    use_key: Optional[str] = None,
) -> list[list[BatchItemType[str]]]:
    """Batch items based on character count.

    Parameters
    ----------
        iterable (Iterable[BatchItemType[str]]): Iterable of items to be batched.
        size (int): Maximum character count for each batch.
        use_key (Optional[str]): Optional key to access item attributes.

    Returns
    -------
        list[list[BatchItemType[str]]]: List of batches, each containing items.

    Example Usage:
        batched_items = batch_by_character_count(["item1", "item2"], size=100)

    """
    return batch_using_func(
        func=len, iterable=iterable, use_key=use_key, size=size
    )


def batch_by_json_mb(
    iterable: Iterable[BatchItemType[str]],
    size: float,
    use_key: Optional[str] = None,
):
    """Batch items based on their JSON size in megabytes.

    Parameters
    ----------
        iterable (Iterable[BatchItemType[str]]): Iterable of items to be batched.
        size (float): Maximum JSON size in megabytes for each batch.
        use_key (Optional[str]): Optional key to access item attributes.

    Returns
    -------
        list[list[BatchItemType[str]]]: List of batches, each containing items.

    Example Usage:
        batched_items = batch_by_json_mb(["item1", "item2"], size=0.1)

    """
    return batch_using_func(
        func=get_json_byte_count, iterable=iterable, size=size, use_key=use_key
    )


def batch_by_item_count(
    iterable: Iterable[Any], size: int
) -> Iterator[list[Any]]:
    """Batch items based on item count.

    Parameters
    ----------
        iterable (Iterable[Any]): Iterable of items to be batched.
        size (int): Maximum number of items for each batch.

    Returns
    -------
        Iterator[list[Any]]: Iterator of batches, each containing items.

    Example Usage:
        batched_items = list(batch_by_item_count(["item1", "item2", "item3"], size=2))

    """
    iterator = iter(iterable)
    while True:
        batch = list(islice(iterator, size))
        if not batch:
            break
        yield batch


def batch_by_json_mb_and_item_count(
    iterable: Iterable[BatchItemType[str]],
    data_size: float,
    item_count: int,
    use_key: Optional[str] = None,
):
    """Batch items based on both JSON size in megabytes and item count.

    Parameters
    ----------
        iterable (Iterable[BatchItemType[str]]): Iterable of items to be batched.
        data_size (float): Maximum JSON size in megabytes for each batch.
        item_count (int): Maximum number of items for each batch.
        use_key (Optional[str]): Optional key to access item attributes.

    Returns
    -------
        list[list[BatchItemType[str]]]: List of batches, each containing items.

    Example Usage:
        batched_items = batch_by_json_mb_and_item_count(["item1", "item2"], data_size=0.1, item_count=2)

    """
    memory_size_bins = batch_using_func(
        func=get_json_byte_count,
        iterable=iterable,
        size=data_size,
        use_key=use_key,
    )
    result = []
    for bin in memory_size_bins:
        if len(bin) > item_count:
            for sub_bin in batch_by_item_count(iterable=bin, size=item_count):
                result.append(sub_bin)
        else:
            result.append(bin)
    return result


__all__ = [
    "assemble_batches",
    "batch_by_token_count",
    "batch_by_character_count",
    "batch_by_item_count",
    "batch_using_func",
]
