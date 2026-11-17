import hashlib
import os
import stat
from collections.abc import Iterator
from pathlib import Path

from builder.jsonio import DuplicateJsonKeyError, canonical_sha256, strict_loads


def read_files(
    root: Path, max_bytes: int
) -> Iterator[tuple[str, str | None, str, object, str | None]]:
    """Yield path, byte hash, status, value, canonical hash; never follow links."""
    discovered = []
    failures = []

    def onerror(error: OSError) -> None:
        try:
            location = Path(os.fsdecode(error.filename)).relative_to(root).as_posix()
            if ".." in Path(location).parts:
                location = "."
        except (TypeError, ValueError, OSError):
            location = "."
        failures.append(location)

    for directory, dirs, files in os.walk(root, followlinks=False, onerror=onerror):
        dirs[:] = sorted(
            d
            for d in dirs
            if not (Path(directory) / d).is_symlink()
            and not getattr(Path(directory) / d, "is_junction", lambda: False)()
        )
        for name in files:
            if name.lower().endswith(".json"):
                discovered.append(Path(directory) / name)
    for path in sorted(discovered):
        relative = path.relative_to(root).as_posix()
        digest, value, canonical = None, None, None
        try:
            if (
                path.is_symlink()
                or not path.resolve().is_relative_to(root)
                or not stat.S_ISREG(path.stat().st_mode)
            ):
                yield relative, None, "unsafe_path", None, None
                continue
            with path.open("rb") as stream:
                raw = stream.read(max_bytes + 1)
            if len(raw) > max_bytes:
                status = "too_large"
            else:
                digest = hashlib.sha256(raw).hexdigest()
                try:
                    value = strict_loads(raw)
                    status = "parsed"
                except DuplicateJsonKeyError:
                    status = "duplicate_json_key"
                except (ValueError, UnicodeError, RecursionError):
                    status = "invalid_json"
                if status == "parsed":
                    try:
                        canonical = canonical_sha256(raw)
                    except RecursionError:
                        # Decoding can succeed at depths too large for traversal.
                        # Keep the parsed record and report the missing hash.
                        pass
        except OSError:
            status = "read_error"
        yield relative, digest, status, value, canonical
    for failure in sorted(failures):
        yield failure, None, "directory_error", None, None
