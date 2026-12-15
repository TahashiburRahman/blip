"""Deterministic release checks. No external systems receive test traffic."""

import io
import math
import random
from http.client import IncompleteRead
from queue import SimpleQueue
from unittest import TestCase
from unittest.mock import Mock, patch
from urllib.request import ProxyHandler, Request

from blip_next.app import App
from blip_next.engine import NoRedirect, get_json, wiki_search
from blip_next.motion import Motion


class Response(io.BytesIO):
    def __init__(self, body, length=None):
        super().__init__(body)
        self.length = length

    def read1(self, size):
        data = self.read(size)
        if self.length is not None:
            self.length -= len(data)
        return data


class TransportTests(TestCase):
    def test_oversized_reply_is_stopped_and_the_response_is_closed(self):
        response = Response(b" " * 262145)
        with patch("blip_next.engine.build_opener") as factory:
            factory.return_value.open.return_value = response
            with self.assertRaisesRegex(ValueError, "too much data"):
                get_json(Request("http://127.0.0.1:11434/api/tags"), 5, local=True)
        proxy, redirect = factory.call_args.args
        self.assertIsInstance(proxy, ProxyHandler)
        self.assertEqual(proxy.proxies, {})
        self.assertIsInstance(redirect, NoRedirect)
        self.assertIsNone(redirect.redirect_request(None, None, 302, "", {}, ""))
        self.assertTrue(response.closed)

    def test_short_read_and_truncation_return_an_error(self):
        response = Response(b'{"ok":true}', length=30)
        with patch("blip_next.engine.build_opener") as factory:
            factory.return_value.open.return_value = response
            with self.assertRaisesRegex(ValueError, "closed the connection early"):
                get_json(Request("https://en.wikipedia.org/"), 5)
        self.assertTrue(response.closed)

    def test_budget_is_rechecked_between_http_reads(self):
        response = Response(b'{"ok":true}')
        with (
            patch("blip_next.engine.build_opener") as factory,
            patch("blip_next.engine.time.monotonic", side_effect=[0, 1, 6]),
        ):
            factory.return_value.open.return_value = response
            with self.assertRaises(TimeoutError):
                get_json(Request("https://en.wikipedia.org/"), 5)
        self.assertTrue(response.closed)

    def test_truncated_response_cannot_leave_request_busy(self):
        app = App.__new__(App)
        app.responses = SimpleQueue()
        with patch("blip_next.app.wiki_search", side_effect=IncompleteRead(b"{}")):
            app.run_request("search", "", "cloud")
        result, sources = app.responses.get_nowait()
        self.assertIn("Couldn't", result)
        self.assertEqual(sources, [])
        with patch("blip_next.app.wiki_search", return_value=[]):
            app.run_request("search", "", "cloud")
        self.assertIn("No Wikipedia matches", app.responses.get_nowait()[0])

    def test_unexpected_search_schema_is_not_reported_as_no_matches(self):
        with self.assertRaisesRegex(ValueError, "unexpected reply"):
            wiki_search("cloud", Mock(return_value={"error": "maintenance"}))
        data = {
            "query": {
                "search": [
                    None,
                    {"pageid": 10, "title": None},
                    {"pageid": 11, "title": "Broken", "snippet": None},
                    {"pageid": 12, "title": "Valid", "snippet": "Still shown"},
                ]
            }
        }
        self.assertEqual(
            wiki_search("cloud", Mock(return_value=data)),
            [("Valid", "Still shown", "https://en.wikipedia.org/?curid=12")],
        )


class SoakTests(TestCase):
    def test_100000_frames_with_suspends_mode_changes_and_resized_desktop(self):
        rng = random.Random(47721)
        motion, x, now = Motion(), 0, 0.0
        for index in range(100_000):
            edge = 0 if index % 131 == 0 else (240 if index % 613 < 270 else 3840)
            now += 4 * 3600 if index % 1597 == 0 else rng.uniform(0.002, 0.07)
            mode = ("Roam", "Follow cursor", "Perch")[(index // 400) % 3]
            target = rng.randint(-100, 4000) if index % 53 < 40 else None
            frame = motion.step(now, x, edge, mode, target)
            if not (
                0 <= frame.x <= edge
                and frame.direction in (-1, 1)
                and 0 <= frame.speed <= 1.000001
                and all(
                    math.isfinite(v) and abs(v) <= 7
                    for v in (frame.lean, frame.scarf, frame.bob, frame.phase)
                )
            ):
                self.fail(f"Invalid movement frame {index}: {frame}")
            if mode == "Perch" and frame.x != min(x, edge):
                self.fail(f"Mascot moved while perched at frame {index}")
            x = frame.x
