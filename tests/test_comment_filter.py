#!/usr/bin/env python3
"""Which comments the on-device filter hides. Finding the code is tested elsewhere."""
from __future__ import annotations

import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATCH = runpy.run_path(str(ROOT / "tools/patch-comment-filter.py"))

class CommentFilterTest(unittest.TestCase):
    def test_runtime_matches_the_python_reference(self) -> None:
        helper = PATCH["runtime_smali"]()
        self.assertIn("Ljava/text/Normalizer;->normalize(", helper)
        self.assertIn("Ljava/util/Locale;->ROOT:Ljava/util/Locale;", helper)
        self.assertIn("Ljava/lang/String;->toLowerCase(Ljava/util/Locale;)", helper)
        self.assertIn('const-string v1, "[^\\\\p{L}\\\\p{N}]+"', helper)
        self.assertEqual(helper.count("Ljava/util/regex/Pattern;->compile"), len(PATCH["PATTERNS"]))
        self.assertEqual(helper.count("Ljava/util/regex/Matcher;->find"), len(PATCH["PATTERNS"]))

    def test_formulaic_comments_are_hidden(self) -> None:
        matching = [
            "why do i get a warning when i follow your page?",
            "your page is so funny",
            "your page is so crazy",
            "YOUR PAGE is hilarious",
            "I love your page.",
            "your posts are funny",
            "Your profile picture is hilarious!",
            "They said your Instagram page is nice", "What page is this?",
            "You're on my page", "That's so funny", "It's really amazing",
            "Do you accept crypto?",
            "DM me the recipe please",
            "Congratulations on winning!",
            "wow", "so funny", "Great post!", "love this", "BRO 💀",
            "The comments never disappoint", "This is so hilarious",
            "You are so funny", "Anyone else watching in 2026?",
            "Who else is here?", "Is it just me or...",
            "What camera do you use?", "lol 😂😂",
            "🔥🔥🔥", "😂😭❤️", "🙌🏻",
            "Follow for follow!", "Promote it on @hype",
            "DM me for collabs", "Free followers",
            "Check out my profile", "Link in my bio",
            "OnlyFans in my bio", "Click the link",
            "Congratulations you won a prize", "Claim your reward",
            "Recover your funds", "Invest in Bitcoin for guaranteed profits",
            "DM on WhatsApp for crypto profit",
            "Your account has been suspended, verify your account",
            "Copyright violation",
            "ＹＯＵＲ　ＰＡＧＥ is so fun",
        ]
        for comment in matching:
            with self.subTest(comment=comment):
                self.assertTrue(PATCH["should_hide"](comment), comment)

    def test_unusual_specific_comments_stay_visible(self) -> None:
        kept = [
            "The pigeon is invoicing the sky.",
            "I heard the microwave ask for overtime",
            "A committee of potatoes approved this",
            "Who gave that possum a forklift licence?",
            "That blender has better acting range than the entire cast.",
            "The photographer needs a raise for this shot.",
            "Why does the blue chair have a traffic ticket?",
            "I use this camera for slow motion archival footage",
            "A crab could have filed the paperwork faster",
            "I would trust that squirrel with my tax return",
        ]
        for comment in kept:
            with self.subTest(comment=comment):
                self.assertFalse(PATCH["should_hide"](comment), comment)
        self.assertFalse(PATCH["should_hide"](None))


if __name__ == "__main__":
    unittest.main()
