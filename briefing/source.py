"""Read and fingerprint the same bytes, rejecting ambiguous JSON."""
import hashlib
import json
from pathlib import Path


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key: " + ascii(key))
        result[key] = value
    return result


def invalid_number(token):
    raise ValueError("invalid number: " + token)


def read_object(path):
    data = Path(path).read_bytes()
    value = json.loads(data.decode("utf-8"), object_pairs_hook=unique,
                       parse_constant=invalid_number)
    if not isinstance(value, dict):
        raise ValueError("expected a JSON object")
    return value, hashlib.sha256(data).hexdigest()
