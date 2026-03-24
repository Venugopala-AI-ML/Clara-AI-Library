import os
import re
from typing import Any, Dict, Iterable, List, Optional, Union

import tiktoken
from beartype.typing import Iterable


class TokenCounter:
    def __init__(self, encoder: "tiktoken.Encoding"):
        self._tknzr = encoder

    def encode(self, text: str) -> list[int]:
        return self._tknzr.encode(text=text)

    def join_encode(
        self, texts: Iterable[str], join_with: str = "\n"
    ) -> list[int]:
        return self.encode(join_with.join([str(s) for s in texts]))

    def decode(self, encoded_text: list[int]) -> str:
        # return ""
        return self._tknzr.decode(tokens=encoded_text)

    @classmethod
    def from_encoding_name(cls, name: str) -> "TokenCounter":
        # return None
        return cls(encoder=tiktoken.get_encoding(encoding_name=name))

    @classmethod
    def from_model_name(cls, name: str) -> "TokenCounter":
        # return None
        return cls(encoder=tiktoken.encoding_for_model(model_name=name))

    def count_tokens(self, s: str) -> int:
        """Counts the number of tokens in string

        Args:
            s (str): input to count

        Returns:
            int: number of tokens

        """
        return len(self.encode(s))

    def count_tokens_iterable(self, si: Iterable[str]) -> int:
        return sum([self.count_tokens(x) for x in si])

    def count_joined_tokens_iterable(
        self, si: Iterable[str], join_with: str = "\n"
    ) -> int:
        """Counts the number of tokens that will be contained after the iterable is joined using a given string

        Args:
            si (Iterable[str]): iterable of strings to count tokens from
            join_with (str): use this to join the iterables before counting tokens

        Returns:
            int: number of tokens

        """
        return self.count_tokens(join_with.join([str(s) for s in si]))


class InferenceTokenCounter:
    """
    Tokenization utility for Cohere Multilingual Embeddings (text only).
    Supports tokenization with specific token limits (512 tokens).
    """

    def __init__(self, max_tokens: Optional[int] = 512):
        """
        Initialize the Cohere Multilingual Tokenizer with token limits.

        Args:
            max_tokens (int, optional): Max tokens to tokenize for text (default is 512)
        """
        self.max_tokens = max_tokens
        self.vocab = {}  # Initialize empty vocab dictionary
        self.reverse_vocab = {}  # Reverse vocab for decoding
        self.token_id = (
            1  # Starting ID for the vocabulary, 0 is reserved for <unk> token
        )

        # Add <unk> (unknown) token to the vocab
        self.vocab["<unk>"] = 0
        self.reverse_vocab[0] = "<unk>"

    def _multilingual_text_tokenize(self, text: str) -> List[str]:
        """
        Custom multilingual text tokenization method.

        Args:
            text (str): Input text to tokenize

        Returns:
            List[str]: Tokenized text
        """
        # Preprocessing: Remove extra whitespaces and fix inconsistent spacing
        text = re.sub(r"\s+", " ", text).strip()

        # Tokenization strategy: Split on whitespace and punctuation
        tokens = re.findall(r"\b\w+\b|[^\w\s]", text)

        # Unicode-aware tokenization: Handle non-Latin scripts
        unicode_tokens = []
        for token in tokens:
            # If token contains non-Latin characters, split them into characters
            if not all(ord(char) < 128 for char in token):
                # Unicode token (likely non-Latin script), split it into individual characters
                unicode_tokens.extend(list(token))
            else:
                # Latin script token, leave as is
                unicode_tokens.append(token)

        return unicode_tokens

    def encode(self, text: str) -> List[int]:
        """
        Tokenizes the input text and returns a list of token IDs.

        Args:
            text (str): The input text to tokenize

        Returns:
            List[int]: List of token IDs
        """
        tokens = self._multilingual_text_tokenize(text)
        token_ids = []
        for token in tokens:
            # Assign a new ID if the token is not in the vocabulary
            if token not in self.vocab:
                self.vocab[token] = self.token_id
                self.reverse_vocab[self.token_id] = token
                self.token_id += 1
            token_ids.append(self.vocab[token])
        return token_ids

    def join_encode(
        self, texts: Iterable[str], join_with: str = "\n"
    ) -> List[int]:
        """
        Tokenizes a list of strings after joining them with a specified delimiter.

        Args:
            texts (Iterable[str]): Iterable of text strings
            join_with (str): String used to join the texts (default is newline)

        Returns:
            List[int]: List of token IDs after joining and tokenizing
        """
        joined_text = join_with.join(
            [str(s) for s in texts if s.strip()]
        )  # Remove empty texts before joining
        return self.encode(joined_text)

    def decode(self, token_ids: List[int]) -> str:
        """
        Decodes a list of token IDs back into a string.

        Args:
            token_ids (List[int]): List of token IDs to decode

        Returns:
            str: The decoded string
        """
        tokens = [
            self.reverse_vocab.get(token_id, "<unk>") for token_id in token_ids
        ]
        return " ".join(tokens)

    def count_tokens(self, text: str) -> int:
        """
        Counts the number of tokens in a given string.

        Args:
            text (str): The input text to count tokens in

        Returns:
            int: The number of tokens
        """
        return len(self.encode(text))

    def count_tokens_iterable(self, texts: Iterable[str]) -> int:
        """Count the number of tokens in an iterable of text strings.

        Args:
            texts (Iterable[str]): Iterable of text strings

        Returns:
            int: Total token count for all texts
        """
        return sum([self.count_tokens(text) for text in texts])

    def count_joined_tokens_iterable(
        self, texts: Iterable[str], join_with: str = "\n"
    ) -> int:
        """Count the number of tokens in an iterable of text strings after joining them with a specified delimiter.

        Args:
            texts (Iterable[str]): Iterable of text strings
            join_with (str): String used to join the texts (default is newline)

        Returns:
            int: Total token count after joining
        """
        joined_text = join_with.join(
            [str(s) for s in texts if s.strip()]
        )  # Remove empty texts
        return self.count_tokens(joined_text)

    def token_summary(self) -> Dict[str, Any]:
        """
        Provide a summary of token specification (max tokens).

        Returns:
            Dict with token specification details
        """
        return {"max_tokens": self.max_tokens}

    @classmethod
    def from_model_name(
        cls, max_tokens: Optional[int] = 512
    ) -> "InferenceTokenCounter":
        """
        Class method to initialize the tokenizer with the provided max tokens.

        Args:
            max_tokens (int, optional): Max tokens to tokenize for text (default is 512)

        Returns:
            CohereMultilingualTokenizer: Instance of the tokenizer
        """
        return cls(max_tokens=max_tokens)


if os.environ.get("TIKTOKEN_CACHE_DIR", None) is not None:
    names_to_encoding_names = {
        'GPT-35-Turbo': 'cl100k_base',
        'GPT-35-Turbo-16K': 'cl100k_base',
        'GPT-4': 'cl100k_base',
        'GPT-4-32K': 'cl100k_base',
        'GPT-4o': 'o200k_base',
        'GPT-4o-Mini': 'o200k_base',
        'o1': 'o200k_base',
        'text-embedding-ada-002': 'cl100k_base',
        'text-embedding-3-small': 'cl100k_base',
        'text-embedding-3-large': 'cl100k_base'
    }
    token_counters: dict[str, TokenCounter] = {}
    for name, encoding_name in names_to_encoding_names.items():
        token_counters[name] = TokenCounter.from_encoding_name(
            name=encoding_name
        )
    del names_to_encoding_names
else:
    token_counters: dict[str, TokenCounter] = {
        "GPT-35-Turbo": TokenCounter.from_model_name(name="gpt-35-turbo"),
        "GPT-35-Turbo-16K": TokenCounter.from_model_name(name="gpt-35-turbo-16k"),
        "GPT-4": TokenCounter.from_model_name(name="gpt-4"),
        "GPT-4-32K": TokenCounter.from_model_name(name="gpt-4-32k"),
        "GPT-4o": TokenCounter.from_model_name(name="gpt-4o"),
        "GPT-4o-Mini": TokenCounter.from_model_name(name="gpt-4o-mini"),
        "o1": TokenCounter.from_model_name(name="o1-preview"),
        "text-embedding-ada-002": TokenCounter.from_model_name(
            name="text-embedding-ada-002"
        ),
        "text-embedding-3-small": TokenCounter.from_model_name(
            name="text-embedding-3-small"
        ),
        "text-embedding-3-large": TokenCounter.from_model_name(
            name="text-embedding-3-large"
        ),
    }

infer_token_counters: dict[str, InferenceTokenCounter] = {
    "Cohere-embed-v3-multilingual": InferenceTokenCounter.from_model_name(
        max_tokens=512
    )
}

__all__ = [
    "token_counters",
    "TokenCounter",
    "InferenceTokenCounter",
    "infer_token_counters",
]
