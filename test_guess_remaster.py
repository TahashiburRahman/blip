from unittest import TestCase

from blip_next.engine import CREATURES, MAX_QUESTIONS, QUESTIONS, Guess


class GuessRemasterTests(TestCase):
    def test_superman_answers_from_familiar_traits(self):
        # Explicit answers rather than reading the deck's own Superman tags.
        answers = {
            "real": False,
            "human": True,
            "hero": True,
            "made": False,
            "magic": False,
            "air": True,
            "wings": False,
            "cape": True,
            "mask": False,
            "weapon": False,
            "red": True,
            "alien": True,
            "power": True,
        }
        game = Guess()
        self.assertEqual(game.question, "real")
        game.answer(False)
        self.assertEqual(game.question, "human")
        while game.question is not None:
            game.answer(answers[game.question])
        self.assertEqual(game.outcome(), "My guess: Superman.")
        self.assertLessEqual(len(game.asked), MAX_QUESTIONS)

    def test_three_skips_never_yield_an_assertive_guess(self):
        game = Guess()
        while game.question is not None:
            game.answer(
                None if len(game.asked) < 3 else game.question in CREATURES["Superman"]
            )
        self.assertEqual(game.left, ["Superman"])
        self.assertIn("not sure", game.outcome())
        self.assertNotIn("My guess:", game.outcome())

    def test_deck_tags_are_unique_and_have_questions(self):
        self.assertEqual(len(set(CREATURES.values())), len(CREATURES))
        for tags in CREATURES.values():
            self.assertTrue(tags <= QUESTIONS.keys())

    def test_undo_restores_previous_question_and_candidates(self):
        game = Guess()
        game.answer(False)
        previous = game.question, game.left[:]
        game.answer(None)
        game.undo()
        self.assertEqual((game.question, game.left), previous)
        self.assertEqual(game.unsure, 0)
