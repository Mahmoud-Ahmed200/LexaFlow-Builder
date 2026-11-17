"""Conservative JSON fingerprints must not silently merge distinct data."""

import copy

import pytest

from builder.jsonio import (
    DuplicateJsonKeyError,
    canonical_sha256,
    lossless_dumps,
    strict_loads,
)


def test_copy_preserves_numeric_tokens_and_independent_containers():
    original = strict_loads("[1.00000000000000001,-0,1E0]", preserve_numbers=True)
    cloned = copy.deepcopy(original)
    assert lossless_dumps(cloned) == "[1.00000000000000001,-0,1E0]"
    cloned.append(2)
    assert len(original) == 3


@pytest.mark.parametrize(
    "raw",
    [
        '{"nodes": [], "nodes": [1]}',
        '{"parameters": {"token": "PRIVATE_A", "token": "PRIVATE_B"}}',
        '{"a": 1, "\\u0061": 2}',
    ],
)
def test_repeated_keys_are_rejected_without_values(raw):
    with pytest.raises(DuplicateJsonKeyError) as error:
        strict_loads(raw)
    assert "PRIVATE" not in str(error.value)
    with pytest.raises(DuplicateJsonKeyError):
        canonical_sha256(raw)


def test_canonical_ignores_formatting_key_order_and_escape_spelling():
    first = '{"b": [1, {"x": "é", "y": true}], "a": null}'
    second = ' { "a": null, "b": [1,{"y":true,"x":"\\u00e9"}] } '
    assert canonical_sha256(first) == canonical_sha256(second)


@pytest.mark.parametrize(
    "first,second",
    [
        ('{"threshold":500}', '{"threshold":501}'),
        ('{"x":1}', '{"x":1.0}'),
        ('{"x":0}', '{"x":-0}'),
        ('{"x":1e0}', '{"x":1E0}'),
        ('{"x":1.00000000000000001}', '{"x":1.00000000000000002}'),
        ('{"x":9007199254740992}', '{"x":9007199254740993}'),
        ('{"x":[1,2]}', '{"x":[2,1]}'),
        ('{"x":1}', '{"x":"1"}'),
        ('{"x":true}', '{"x":1}'),
        ('{"x":null}', "{}"),
        ('{"position":[0,0]}', '{"position":[1,0]}'),
        ('{"x":1}', '{"x":{"text":"1"}}'),
    ],
)
def test_canonical_preserves_content_and_numeric_precision(first, second):
    assert canonical_sha256(first) != canonical_sha256(second)


@pytest.mark.parametrize("raw", ["NaN", "Infinity", "-Infinity", "1e9999"])
def test_both_decoders_reject_nonfinite_numbers(raw):
    with pytest.raises(ValueError):
        strict_loads(raw)
    with pytest.raises(ValueError):
        canonical_sha256(raw)
