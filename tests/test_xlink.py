import contextlib
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "xlink"
LOADER = SourceFileLoader("xlink", str(SCRIPT))
xlink = module_from_spec(spec_from_loader(LOADER.name, LOADER))
LOADER.exec_module(xlink)


class XlinkTest(unittest.TestCase):
    def test_text_and_quote_with_multiple_links(self):
        data = {"tweet": {
            "author": {"name": "Sample", "screen_name": "sample"},
            "text": "Hello\x1b world",
            "quote": {"author": {"screen_name": "example"}, "text": "quoted text"},
        }}
        argv = ["xlink", "https://other.example/x.com/sample/status/12",
                "https://twitter.com/sample/status/34?s=20"]
        output, errors = io.StringIO(), io.StringIO()
        with patch.object(sys, "argv", argv), \
                patch.object(xlink, "open_url",
                             return_value=io.BytesIO(json.dumps(data).encode())) as fetch, \
                contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            self.assertEqual(xlink.main(), 1)
        fetch.assert_called_once_with("https://api.fxtwitter.com/sample/status/34", timeout=20)
        self.assertIn("expected an X or Twitter status URL", errors.getvalue())
        self.assertIn("Hello world", output.getvalue())
        self.assertIn("--- quoting @example: quoted text", output.getvalue())

    def test_media_options_with_real_ffmpeg(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            fixture = root / "fixture.mp4"
            subprocess.run(
                ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=64x64:r=12:d=2",
                 "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
                 "-c:v", "mpeg4", "-c:a", "aac", str(fixture)],
                check=True, timeout=15,
            )
            post = {"tweet": {"text": "Media fixture", "media": {"all": [
                {"type": "photo", "url": "https://pbs.twimg.com/media/fixture?format=png"},
                {"type": "video", "url": "https://video.twimg.com/fixture.mp4"},
            ]}}}

            def open_fixture(url, timeout):
                if url.startswith("https://api.fxtwitter.com/"):
                    return io.BytesIO(json.dumps(post).encode())
                if url.startswith("https://pbs.twimg.com/"):
                    return io.BytesIO(b"photo fixture")
                return fixture.open("rb")

            output = root / "output"
            argv = ["xlink", "--frames", "2", "--audio", "--output-dir", str(output),
                    "https://x.com/i/web/status/42"]
            with patch.object(sys, "argv", argv), patch.object(xlink, "open_url", open_fixture), \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(xlink.main(), 0)
            (saved,) = output.glob("x-42-*")
            self.assertEqual((saved / "photo0.png").read_bytes(), b"photo fixture")
            self.assertEqual((saved / "video1.mp4").stat().st_size, fixture.stat().st_size)
            for filename, codec in [("video1.mp3", "mp3"), ("video1_f01.jpg", "mjpeg"),
                                    ("video1_f02.jpg", "mjpeg")]:
                report = subprocess.check_output(
                    ["ffprobe", "-v", "error", "-show_entries", "stream=codec_name",
                     "-of", "csv=p=0", str(saved / filename)], text=True,
                )
                self.assertEqual(report.strip(), codec)

    def test_media_urls_cannot_send_requests_to_other_hosts(self):
        with patch.object(xlink, "open_url") as fetch:
            with self.assertRaises(ValueError):
                xlink.fetch("https://video.twimg.com.other.example/clip", Path("unused"),
                            "video.twimg.com")
        fetch.assert_not_called()


if __name__ == "__main__":
    unittest.main()
