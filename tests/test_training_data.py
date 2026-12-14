import unittest

from rule_data.time_days import HOLDOUT_DAY_FACTS, HOLDOUT_HOURS, generate_all
from training_data.build import HELDOUT_PATTERN, STRAY_SCRIPT, _msg


class TrainingDataTests(unittest.TestCase):
    def test_clock_hours_released_by_d029(self):
        # D-029 retired the clock-hour hold-out: hours 8, 9, 10, 13, 14 are
        # legitimately in training data now, so the tripwire must stay inert
        # for them (and for ordinary hours). It exists so a future hold-out
        # pattern can be re-armed in one place without editing build().
        for text in ("Ssaawa 1:00pm", "Ssaawa 8:00am", "Ssaawa 11:00am"):
            self.assertIsNone(HELDOUT_PATTERN.search(text))
        self.assertEqual(HOLDOUT_HOURS, frozenset())

    def test_heldout_day_facts_still_excluded(self):
        # D-029 kept the D-020 day-fact hold-out: generated rule data must
        # never teach these (kind, day) facts, even though clock hours are
        # released. Guards against silently re-introducing benchmark leakage.
        for fact in (("tomorrow", "Lwokubiri"), ("next", "Lwokuna"), ("yesterday", "Lwokutaano")):
            self.assertIn(fact, HOLDOUT_DAY_FACTS)
        blob = " ".join(row["question"] + " " + row["answer"] for row in generate_all())
        self.assertNotIn("Leero Lwokubiri. Enkya lujja kuba lunaku ki?", blob)
        self.assertNotIn("Olunaku oluddako Lwokuna lunaku ki?", blob)
        self.assertNotIn("Jjo lwabade Lwokutaano. Leero lunaku ki?", blob)
        # Released hours do appear (proves the exclusion above is specific,
        # not an accident of generate_all() returning nothing useful).
        self.assertIn("Ssaawa 1:00pm", blob)

    def test_stray_script_guard_still_active(self):
        # The guard that replaces hour-based protection: training rows must
        # not contain CJK/Cyrillic/kana/Hangul/fullwidth script (D-034).
        self.assertIsNotNone(STRAY_SCRIPT.search("hello \u4e16\u754c"))
        self.assertIsNone(STRAY_SCRIPT.search("Ssaawa ssatu ez'okumakya"))

    def test_message_shape(self):
        r = _msg("x", "s", "q", "a")
        self.assertEqual([m["role"] for m in r["messages"]], ["user", "assistant"])


if __name__ == "__main__":
    unittest.main()
