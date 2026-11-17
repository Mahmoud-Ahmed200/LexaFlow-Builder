import hashlib
import json
import math
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

CANONICAL_STRATEGY = "json_keys_sorted_numeric_lexemes_v1"


class DuplicateJsonKeyError(ValueError):
    """An object contains repeated keys; never include their values in errors."""


@dataclass(frozen=True)
class NumberToken:
    text: str


def reject_constant(value: str) -> None:
    raise ValueError("nonstandard JSON constant")


def finite_float(value: str) -> float:
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("numeric value exceeds supported range")
    return number


def unique_object(pairs: list[tuple[str, Any]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateJsonKeyError("repeated JSON object key")
        result[key] = value
    return result


def strict_loads(raw: str | bytes, *, preserve_numbers: bool = False) -> Any:
    def integer(text: str) -> int | NumberToken:
        number = int(text)
        return NumberToken(text) if preserve_numbers else number

    def floating(text: str) -> float | NumberToken:
        number = finite_float(text)
        return NumberToken(text) if preserve_numbers else number

    return json.loads(
        raw,
        object_pairs_hook=unique_object,
        parse_constant=reject_constant,
        parse_int=integer,
        parse_float=floating,
    )


def _canonical_tokens(value: Any) -> Iterator[str]:
    if isinstance(value, NumberToken):
        yield value.text
    elif isinstance(value, dict):
        yield "{"
        for index, key in enumerate(sorted(value)):
            if index:
                yield ","
            yield json.encoder.encode_basestring_ascii(key)
            yield ":"
            yield from _canonical_tokens(value[key])
        yield "}"
    elif isinstance(value, list):
        yield "["
        for index, item in enumerate(value):
            if index:
                yield ","
            yield from _canonical_tokens(item)
        yield "]"
    elif isinstance(value, str):
        yield json.encoder.encode_basestring_ascii(value)
    else:
        yield json.dumps(value, ensure_ascii=True, allow_nan=False)


def canonical_sha256(raw: str | bytes) -> str:
    """Ignore key order/formatting, preserving every field and number token."""
    digest = hashlib.sha256()
    for token in _canonical_tokens(strict_loads(raw, preserve_numbers=True)):
        digest.update(token.encode("ascii"))
    return digest.hexdigest()


def lossless_dumps(value: Any) -> str:
    """Serialize a tree containing NumberToken without float rounding."""
    return "".join(_canonical_tokens(value))
