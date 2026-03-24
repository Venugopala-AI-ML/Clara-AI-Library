import hashlib
import inspect
import os
import re
from pathlib import Path

import click

# from tqdm.auto import tqdm
import tiktoken
import tiktoken_ext.openai_public
from tiktoken.load import check_hash
from urlpath import URL

re_flags = re.DOTALL
load_bpe_pattern = re.compile("^.+load_tiktoken_bpe[(]([^)]+)[)].+$", re_flags)
url_pattern = re.compile('^[^\"]+\"(https[:][/]{2}[^\"]+)\"[^e]*(?:expected_hash.*?=\s*\"([0-9a-fA-F]+)\")?.*$', re_flags)


def get_url_for_encoding_for_model(model_name: str) -> tuple[URL, str]:
    """Get the URL and hash for the encoding for a model."""
    encoding_name = tiktoken.encoding_name_for_model(model_name=model_name)
    encoding_func = getattr(tiktoken_ext.openai_public, encoding_name)
    src_str = inspect.getsource(encoding_func)
    load_bpe_mo = load_bpe_pattern.match(src_str)
    if not load_bpe_mo:
        raise ValueError("regex didn't match the load bpe function")
    func_str = load_bpe_mo.group(1)
    url_mo = url_pattern.match(func_str)
    if not url_mo:
        raise ValueError("regex didn't match the url and hash")
    url_str, hash_str = url_mo.groups()
    return URL(url_str), hash_str


def download_file(url: URL, hash_str: str) -> None:
    """Download a file from a URL and check the hash."""
    tiktoken_cache_dir = Path(
        os.environ.get("TIKTOKEN_CACHE_DIR", "./tiktoken_cache")
    )
    cache_key = hashlib.sha1(str(url).encode()).hexdigest()
    local_file = tiktoken_cache_dir / cache_key 
    with url.get(stream=True) as response:
        response.raise_for_status()
        with local_file.open('wb') as file:
            # Download the file in chunks to avoid memory overload
            for chunk in response.iter_content(chunk_size=8192):
                file.write(chunk)
        with local_file.open('rb') as file:
            file_bytes = file.read()
        if not check_hash(file_bytes, hash_str):
            raise RuntimeError(
                f"{url} file hash does not match expected hash"
            )


@click.command
def main() -> None:
    """Precache the tiktoken encodings for the models."""
    name_mapping_models = {
        "GPT-35-Turbo": "gpt-35-turbo",
        "GPT-35-Turbo-16K": "gpt-35-turbo-16k",
        "GPT-4": "gpt-4",
        "GPT-4-32K": "gpt-4-32k",
        "GPT-4o": "gpt-4o",
        "GPT-4o-Mini": "gpt-4o-mini",
        "o1": "o1-preview",
        "text-embedding-ada-002": "text-embedding-ada-002",
        "text-embedding-3-small": "text-embedding-3-small",
        "text-embedding-3-large": "text-embedding-3-large"
    }
    names_to_encoding_names = {}
    names_to_url_and_hash = {}
    for name, model_name in name_mapping_models.items():
        encoding_name = tiktoken.encoding_name_for_model(model_name=model_name)
        names_to_encoding_names[name] = encoding_name
        names_to_url_and_hash[name] = get_url_for_encoding_for_model(model_name)
    
    tiktoken_cache_dir = Path("./tiktoken_cache")
    os.environ["TIKTOKEN_CACHE_DIR"] = str(tiktoken_cache_dir.absolute())
    tiktoken_cache_dir.mkdir(parents=True, exist_ok=True)
    completed_items = set()
    for _, url_hash_tup in names_to_url_and_hash.items():  # tqdm(
    #     names_to_url_and_hash.items(), 
    #     desc='Downloading Cache Items'
    # ):
        url, hash_str = url_hash_tup
        if url in completed_items:
            continue
        download_file(url=url, hash_str=hash_str)


if __name__ == "__main__":
    main()
