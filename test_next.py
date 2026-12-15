import json
from unittest import TestCase
from unittest.mock import Mock
from urllib.error import HTTPError

from blip_next.app import App
from blip_next.engine import (
    CREATURES,
    MAX_QUESTIONS,
    Focus,
    Guess,
    ask_local,
    wiki_search,
)


class GameTests(TestCase):
    def test_every_card_is_guessed_from_correct_answers(self):
        for name, tags in CREATURES.items():
            with self.subTest(card=name):
                game = Guess()
                while game.question:
                    game.answer(game.question in tags)
                self.assertEqual(game.left, [name])
                self.assertLessEqual(len(game.asked), MAX_QUESTIONS)

    def test_uncertain_answers_do_not_make_up_a_guess(self):
        game = Guess()
        while game.question:
            game.answer(None)
        self.assertTrue(game.outcome().startswith("I couldn't guess"))
        self.assertLessEqual(len(game.asked), MAX_QUESTIONS)

    def test_focus_expiry_fires_once_and_cancel_is_quiet(self):
        tick = [50]
        timer = Focus(lambda: tick[0])
        timer.start(5)
        self.assertEqual(timer.remaining(), 300)
        tick[0] += 299.5
        self.assertEqual(timer.remaining(), 1)
        self.assertFalse(timer.poll())
        tick[0] += 0.5
        self.assertTrue(timer.poll())
        self.assertFalse(timer.poll())
        timer.start(25)
        timer.stop()
        self.assertIsNone(timer.remaining())


class ProviderTests(TestCase):
    def test_search_returns_only_safe_wikipedia_links_and_plain_text(self):
        fetch = Mock(
            return_value={
                "query": {
                    "search": [
                        {
                            "title": "Cloud",
                            "snippet": "<span>Cloud &amp; mist</span>",
                            "pageid": 31,
                        },
                        {
                            "title": "Fake",
                            "snippet": "",
                            "pageid": "https://invalid.test",
                        },
                    ]
                }
            }
        )
        self.assertEqual(
            wiki_search("cloud", fetch),
            [("Cloud", "Cloud & mist", "https://en.wikipedia.org/?curid=31")],
        )
        request = fetch.call_args.args[0]
        self.assertTrue(
            request.full_url.startswith("https://en.wikipedia.org/w/api.php?")
        )

    def test_local_request_is_loopback_only_with_remote_tags_rejected(self):
        fetch = Mock(
            side_effect=[
                {"models": [{"name": "tester:latest"}]},
                {"message": {"content": "A short answer"}},
            ]
        )
        self.assertEqual(ask_local("tester", "hello", fetch), "A short answer")
        req1, req2 = (c.args[0] for c in fetch.call_args_list)
        self.assertEqual(req1.full_url, "http://127.0.0.1:11434/api/tags")
        self.assertEqual(req2.full_url, "http://127.0.0.1:11434/api/chat")
        self.assertTrue(all(c.kwargs["local"] for c in fetch.call_args_list))
        self.assertFalse(json.loads(req2.data)["stream"])
        remote = Mock(
            return_value={
                "models": [{"name": "tester:latest", "remote_model": "another"}]
            }
        )
        with self.assertRaises(ValueError):
            ask_local("tester", "hello", remote)
        remote.assert_called_once()

    def test_research_passes_snippet_as_untrusted_data(self):
        fetch = Mock(
            side_effect=[
                {"models": [{"name": "tester:latest"}]},
                {"message": {"content": "Maybe [1]"}},
            ]
        )
        ask_local(
            "tester",
            "what is this?",
            fetch,
            sources=[
                ("Source", "A factual snippet", "https://en.wikipedia.org/?curid=1")
            ],
        )
        body = json.loads(fetch.call_args.args[0].data)
        self.assertIn("untrusted data", body["messages"][0]["content"])
        self.assertIn("[1] Source: A factual snippet", body["messages"][1]["content"])

    def test_provider_errors_are_recoverable(self):
        app = App.__new__(App)
        app.responses = Mock()
        with unittest_patch_search(
            HTTPError("https://en.wikipedia.org", 429, "rate limit", None, None)
        ):
            app.run_request("search", "", "cloud")
        self.assertIn("Couldn't reach", app.responses.put.call_args.args[0][0])


def unittest_patch_search(error):
    from unittest.mock import patch

    return patch("blip_next.app.wiki_search", side_effect=error)


class DrawingTests(TestCase):
    def test_old_doodle_callbacks_cannot_touch_new_strokes(self):
        app = App.__new__(App)
        app.closed = False
        app.draw_phase = 1
        app.draw_generation = 12
        app.paths = [([(1, 2)], "#abc")]
        app.draw_next(0, 1, 11)
        self.assertEqual(app.paths, [([(1, 2)], "#abc")])


class TrayCloseTests(TestCase):
    def test_close_menu_event_exits_before_scheduling_a_tick(self):
        app = App.__new__(App)
        app.closed = False
        app.tray_events = Mock()
        app.tray_events.get_nowait.return_value = "quit"
        app.quit = Mock()
        app.tick()
        app.quit.assert_called_once_with()

    def test_shutdown_hides_tray_and_destroys_tk(self):
        app = App.__new__(App)
        app.tray, app.root = Mock(), Mock()
        app.quit()
        self.assertTrue(app.closed)
        self.assertIs(app.tray.visible, False)
        app.tray.stop.assert_called_once_with()
        app.root.destroy.assert_called_once_with()


class ClassicArtTests(TestCase):
    def test_original_palette_and_banana_fit_the_shaped_mascot(self):
        from blip_next.art import PET_SIZE, keeper
        from blip_next.native import ShapeAdapter

        colors = set()
        fake = Mock()

        def record(*args, **kwargs):
            colors.add(kwargs.get("fill"))

        fake.create_oval.side_effect = fake.create_polygon.side_effect = record
        fake.create_line.side_effect = record
        painter = ShapeAdapter(fake, *PET_SIZE)
        keeper(painter)
        self.assertTrue({"#f6c65a", "#d94d4e", "#eaf7ff", "#ffcf59"} <= colors)
        margin = painter.mask.getbbox()
        self.assertTrue(0 < margin[0] < margin[2] < PET_SIZE[0])
        self.assertTrue(0 < margin[1] < margin[3] < PET_SIZE[1])
        self.assertEqual(painter.mask.getpixel((0, 0)), 0)
        original = painter.mask.tobytes()
        painter.reset()
        keeper(painter, drawing=True)
        self.assertNotEqual(original, painter.mask.tobytes())
