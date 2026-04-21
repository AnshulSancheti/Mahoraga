import asyncio
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))


class FakeUploadFile:
    content_type = "video/mp4"
    filename = "clip.mp4"

    def __init__(self, chunks: list[bytes]):
        self._chunks = list(chunks)

    async def read(self, size: int = -1) -> bytes:
        if not self._chunks:
            return b""
        return self._chunks.pop(0)


class FakeDb:
    def __init__(self):
        self.added = []
        self.committed = 0

    def add(self, job):
        self.added.append(job)

    def commit(self):
        self.committed += 1


class UploadLifecycleTests(unittest.TestCase):
    def test_enqueue_failure_marks_job_failed_and_deletes_saved_upload(self):
        from routes import upload

        db = FakeDb()
        saved_keys = []
        deleted_keys = []

        async def save(key, data):
            saved_keys.append((key, data))
            return key

        fake_storage = SimpleNamespace(save=save, delete=lambda key: deleted_keys.append(key))
        failing_process = SimpleNamespace(delay=Mock(side_effect=RuntimeError("redis down")))

        with patch.object(upload, "storage", fake_storage), patch.object(
            upload, "process_video", failing_process
        ):
            with self.assertRaisesRegex(Exception, "queue processing job"):
                asyncio.run(upload.upload_video(FakeUploadFile([b"video"]), db))

        self.assertEqual(len(saved_keys), 1)
        self.assertEqual(len(deleted_keys), 1)
        self.assertEqual(db.added[0].status, "failed")
        self.assertIn("redis down", db.added[0].error)


if __name__ == "__main__":
    unittest.main()
