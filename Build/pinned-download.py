"""Publish an upstream archive only after its pinned SHA-256 matches."""
import hashlib
from http.client import IncompleteRead
from pathlib import Path
import shutil
import tempfile
from urllib.request import Request, urlopen
import uuid


def sha256(path):
    with Path(path).open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def download_pinned(path, candidates, expected):
    path = Path(path)
    if path.exists():
        if sha256(path) == expected:
            return
        path.rename(path.with_name(path.name + ".invalid-" + uuid.uuid4().hex))
    for index, candidate in enumerate(candidates):
        print(f"Downloading {path.name} from source {index + 1}", flush=True)
        temporary = None
        try:
            request = Request(candidate, headers={"User-Agent": "Oreki-OpenCore-CI/1.0"})
            with tempfile.NamedTemporaryFile(mode="wb", dir=path.parent, prefix=path.name + ".", suffix=".part", delete=False) as output:
                temporary = Path(output.name)
                with urlopen(request, timeout=90) as response:
                    shutil.copyfileobj(response, output)
            if sha256(temporary) != expected:
                raise ValueError(f"Unexpected SHA-256: {path.name}")
            try:
                temporary.replace(path)
            except OSError:
                try:
                    published = sha256(path) == expected
                except OSError:
                    published = False
                if not published:
                    raise
            return
        except (OSError, ValueError, IncompleteRead) as error:
            if index == len(candidates) - 1:
                raise RuntimeError(f"No verified source for {path.name}") from error
            print(f"Source {index + 1} failed verification or download", flush=True)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
