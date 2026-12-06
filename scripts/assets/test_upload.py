import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from upload import validate_name, validate_url, copy_bounded, upload, digest

class UploadTests(unittest.TestCase):
    def test_names(self):
        self.assertEqual(validate_name("bgm", "river.mp3"), "audio/mpeg")
        for kind, name in [("bgm", "../river.mp3"), ("videos", "a.mp3"), ("bgm", "a b.mp3"), ("unknown", "a.mp3")]:
            with self.assertRaises(ValueError):
                validate_name(kind, name)

    def test_url(self):
        with patch("upload.socket.getaddrinfo", return_value=[(None,None,None,None,("8.8.8.8",443))]):
            self.assertEqual(validate_url("https://example.com/x?token=1", {"example.com"}), "https://example.com/x?token=1")
        for url in ["http://example.com/x", "https://other.com/x", "https://user@example.com/x"]:
            with self.assertRaises(ValueError):
                validate_url(url, {"example.com"})
        with patch("upload.socket.getaddrinfo", return_value=[(None,None,None,None,("127.0.0.1",443))]):
            with self.assertRaises(ValueError):
                validate_url("https://example.com/x", {"example.com"})

    def test_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a"
            with patch("upload.MAX_BYTES", 3):
                copy_bounded(io.BytesIO(b"abc"), path)
                self.assertEqual(path.read_bytes(), b"abc")
                for data in [b"", b"abcd"]:
                    with self.assertRaises(ValueError):
                        copy_bounded(io.BytesIO(data), path)

    def test_upload_and_collision(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "river.mp3"
            path.write_bytes(b"audio")
            drive = MagicMock()
            folders = [{"id":"folder", "name":"bgm", "mimeType":"application/vnd.google-apps.folder"}]
            media = MagicMock()
            with patch("upload.children", side_effect=[folders, []]):
                self.assertEqual(upload(drive, "root", "bgm", "river.mp3", path, "audio/mpeg", media), "uploaded")
            drive.files().create.assert_called_once()
            drive.reset_mock()
            with patch("upload.children", side_effect=[folders, [{"name":"river.mp3", "md5Checksum":digest(path)}]]):
                self.assertEqual(upload(drive, "root", "bgm", "river.mp3", path, "audio/mpeg", media), "unchanged")
            with patch("upload.children", side_effect=[folders, [{"name":"river.wav"}]]):
                with self.assertRaises(ValueError):
                    upload(drive, "root", "bgm", "river.mp3", path, "audio/mpeg", media)
            drive.files().create.assert_not_called()

if __name__ == "__main__":
    unittest.main()
