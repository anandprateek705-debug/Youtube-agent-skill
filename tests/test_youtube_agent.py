import unittest

from youtube_agent import AgentError, extract_video_id, parse_duration


class URLParsingTests(unittest.TestCase):
    def test_watch_url(self):
        self.assertEqual(extract_video_id("https://www.youtube.com/watch?v=abcdefghijk"), "abcdefghijk")

    def test_short_url_with_tracking(self):
        self.assertEqual(extract_video_id("https://youtu.be/abcdefghijk?si=abc"), "abcdefghijk")

    def test_shorts_url(self):
        self.assertEqual(extract_video_id("https://www.youtube.com/shorts/abcdefghijk"), "abcdefghijk")

    def test_live_url(self):
        self.assertEqual(extract_video_id("https://youtube.com/live/abcdefghijk"), "abcdefghijk")

    def test_bare_id(self):
        self.assertEqual(extract_video_id("abcdefghijk"), "abcdefghijk")

    def test_invalid_url(self):
        with self.assertRaises(AgentError):
            extract_video_id("https://example.com/not-youtube")


class DurationTests(unittest.TestCase):
    def test_duration(self):
        self.assertEqual(parse_duration("PT1H2M3S"), "1:02:03")

    def test_minutes_seconds(self):
        self.assertEqual(parse_duration("PT5M9S"), "0:05:09")


if __name__ == "__main__":
    unittest.main()
