import sys
import unittest
from pathlib import Path
from unittest.mock import patch


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))


class MediaPipelineValidationTests(unittest.TestCase):
    def test_design_shorts_rejects_segments_longer_than_75_seconds(self):
        from services import claude_service

        transcript = [
            {"text": "First sentence.", "start_ms": 0, "end_ms": 30000},
            {"text": "Second sentence.", "start_ms": 30000, "end_ms": 90000},
        ]
        raw_design = """
        [{
          "title": "Too long",
          "hook_text": "Bad segment",
          "score": 8,
          "rationale": "Too long",
          "segments": [{"start_ms": 0, "end_ms": 90000}]
        }]
        """

        with patch.object(claude_service, "_chat", return_value=raw_design):
            with self.assertRaisesRegex(RuntimeError, "duration"):
                claude_service.design_shorts(transcript, max_shorts=1)

    def test_ffmpeg_timeout_errors_are_actionable(self):
        from services import ffmpeg_service

        with patch("subprocess.run", side_effect=TimeoutError("expired")):
            with self.assertRaisesRegex(RuntimeError, "timed out"):
                ffmpeg_service.get_duration("video.mp4")


if __name__ == "__main__":
    unittest.main()
