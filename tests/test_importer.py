import unittest, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from importer import validate_url
class ImporterTests(unittest.TestCase):
    def test_supported(self):
        for url in ["https://www.youtube.com/watch?v=abcdefghijk","https://youtu.be/abcdefghijk","https://www.youtube.com/shorts/abcdefghijk","https://www.twitch.tv/videos/12345","https://clips.twitch.tv/TestClip","https://kick.com/video/abc-123","https://kick.com/streamer?clip=clip_123"]:
            self.assertEqual(validate_url(url),url)
    def test_reject(self):
        for url in ["http://www.youtube.com/watch?v=abcdefghijk","https://localhost/video","https://twitch.tv.evil.example/videos/123","https://youtube.com/playlist?list=x","https://kick.com/streamer","https://user@kick.com/video/abc"]:
            with self.assertRaises(ValueError):validate_url(url)
