"""Regression tests for publishing and retrying pinned downloads."""
import hashlib
from http.client import IncompleteRead
import importlib.util
import io
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor

spec = importlib.util.spec_from_file_location("pinned_download", Path(__file__).with_name("pinned-download.py"))
download = importlib.util.module_from_spec(spec)
spec.loader.exec_module(download)


class PinnedDownloadTests(unittest.TestCase):
    def test_locked_matching_cache_can_be_reused(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "archive.zip"
            good = b"verified archive"

            def publish_while_downloading(*args, **kwargs):
                path.write_bytes(good)
                return io.BytesIO(good)

            with patch.object(download, "urlopen", side_effect=publish_while_downloading):
                with patch.object(Path, "replace", side_effect=PermissionError("target is open")):
                    download.download_pinned(path, ["https://source.invalid"], hashlib.sha256(good).hexdigest())
            self.assertEqual(path.read_bytes(), good)
            self.assertEqual(list(path.parent.glob("*.part")), [])

    def test_locked_mismatching_cache_is_not_accepted(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "archive.zip"
            good = b"verified archive"

            def publish_wrong_content(*args, **kwargs):
                path.write_bytes(b"different archive")
                return io.BytesIO(good)

            with patch.object(download, "urlopen", side_effect=publish_wrong_content):
                with patch.object(Path, "replace", side_effect=PermissionError("target is open")):
                    with self.assertRaises(RuntimeError):
                        download.download_pinned(path, ["https://source.invalid"], hashlib.sha256(good).hexdigest())
            self.assertEqual(path.read_bytes(), b"different archive")
            self.assertEqual(list(path.parent.glob("*.part")), [])

    def test_parallel_downloads_have_distinct_temporary_files(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "archive.zip"
            good = b"verified archive"
            expected = hashlib.sha256(good).hexdigest()
            barrier = threading.Barrier(2)
            observed = []
            original_sha256 = download.sha256

            def inspect_hash(candidate):
                if Path(candidate).suffix == ".part":
                    observed.append(str(candidate))
                    barrier.wait(timeout=10)
                return original_sha256(candidate)

            with patch.object(download, "urlopen", side_effect=lambda *args, **kwargs: io.BytesIO(good)):
                with patch.object(download, "sha256", side_effect=inspect_hash):
                    with ThreadPoolExecutor(max_workers=2) as pool:
                        futures = [pool.submit(download.download_pinned, path, ["https://source.invalid"], expected) for _ in range(2)]
                        for future in futures:
                            future.result()
            self.assertEqual(len(set(observed)), 2)
            self.assertEqual(path.read_bytes(), good)
            self.assertEqual(list(path.parent.glob("*.part")), [])

    def test_interrupted_chunked_response_falls_back(self):
        class InterruptedResponse(io.BytesIO):
            def read(self, size=-1):
                raise IncompleteRead(b"partial")

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "archive.zip"
            good = b"verified archive"
            digest = hashlib.sha256(good).hexdigest()
            with patch.object(download, "urlopen", side_effect=[InterruptedResponse(), io.BytesIO(good)]) as opener:
                download.download_pinned(path, ["https://first.invalid", "https://second.invalid"], digest)
            self.assertEqual(opener.call_count, 2)
            self.assertEqual(path.read_bytes(), good)

    def test_corrupt_response_falls_back_before_publication(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "archive.zip"
            good = b"verified archive"
            digest = hashlib.sha256(good).hexdigest()
            with patch.object(download, "urlopen", side_effect=[io.BytesIO(b"truncated"), io.BytesIO(good)]):
                download.download_pinned(path, ["https://first.invalid", "https://second.invalid"], digest)
            self.assertEqual(path.read_bytes(), good)

    def test_invalid_cache_is_preserved_and_retried(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "archive.zip"
            path.write_bytes(b"old corrupt archive")
            good = b"verified archive"
            with patch.object(download, "urlopen", return_value=io.BytesIO(good)):
                download.download_pinned(path, ["https://source.invalid"], hashlib.sha256(good).hexdigest())
            self.assertEqual(path.read_bytes(), good)
            self.assertEqual(next(path.parent.glob("archive.zip.invalid-*")).read_bytes(), b"old corrupt archive")

    def test_invalid_response_never_becomes_final_cache(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "archive.zip"
            with patch.object(download, "urlopen", return_value=io.BytesIO(b"truncated")):
                with self.assertRaises(RuntimeError):
                    download.download_pinned(path, ["https://source.invalid"], hashlib.sha256(b"complete").hexdigest())
            self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
