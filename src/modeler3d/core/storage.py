"""File access. Keeping it here lets the domain code stay free of input/output."""
import json
import os
import tempfile
from pathlib import Path

from modeler3d.core.errors import HarnessError


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise HarnessError(f"file not found: {path}") from error
    except OSError as error:
        raise HarnessError(f"cannot read {path}: {error.strerror or error}") from error
    except json.JSONDecodeError as error:
        raise HarnessError(f"invalid JSON in {path}: {error}") from error


def read_text(path):
    """Text with its original line endings."""
    try:
        return Path(path).read_bytes().decode("utf-8")
    except FileNotFoundError as error:
        raise HarnessError(f"file not found: {path}") from error
    except OSError as error:
        raise HarnessError(f"cannot read {path}: {error.strerror or error}") from error


def write_text(path, text):
    """Atomic write: readers never see a half-written file."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=target.parent, suffix=".tmp")
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(text.encode("utf-8"))
        os.replace(temporary, target)
    except OSError:
        Path(temporary).unlink(missing_ok=True)  # a failed write leaves nothing behind
        raise
    return target


def write_json(path, data):
    return write_text(path, json.dumps(data, indent=1, ensure_ascii=False) + "\n")
