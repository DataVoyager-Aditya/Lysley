import unittest

from words import mentions_any, plain, printable, signs


class Words(unittest.TestCase):
    def test_plain(self):
        self.assertEqual(plain("  The Chain-Rule, in 10 min!! "), "the chain rule in 10 min")
        self.assertEqual(plain("ＣＨＡＩＮ"), "chain")  # wide letters
        self.assertEqual(plain("x² and x^2"), "x2 and x2")

    def test_a_sign_can_be_the_only_difference(self):
        for text, words in (("C++ and C#", "cpp and csharp"), ("C++17", "cpp17"), ("A* search", "a star search"),
                            ("B+ trees", "b plus trees"), ("B+Tree", "b plus tree"), ("B+-tree", "b plus tree"),
                            ("B +tree", "b plus tree"), ("B+ ट्री", "b plus ट्री"), ("B-tree", "b tree"), ("*a* and **c**", "a and c"),
                            ("a+b, a*b", "a b a b"), ("(b+ 1)", "b 1"), ("Vitamin C.", "vitamin c"),
                            ("B♭ and F♯ major", "b flat and fsharp major")):
            with self.subTest(text):
                self.assertEqual(plain(text), words)

    def test_signs(self):
        for text, found in (("1/(1+x)", "/+"), ("x^2 ≤ 4", "^≤"), ("5 − 3 and 5-3", "−-"), ("50% of a*b", "%*"), ("a != b", "≠"), ("x², x^2, eˣ", "^^^"), ("Chain rule, please!", ""),
                            ("What does @ mean?", "@"), ("$ to €", "$€"), ("Play the 🎸", "🎸"),
                            ("chain-rule, u-substitution, 3-dimensional, carbon-14, cross-section, semi-log plot", ""),
                            ("x-1, a-b, x-sin x, sinx-cosx, 1-cos2θ, 1-cosecx, x-Arctan(x), 1-tanhx, x-ln 2x, 1-cos(nx)", "-" * 10)):
            with self.subTest(text):
                self.assertEqual(signs(text), found)

    def test_mentions_any(self):
        for title, name, expected in (
            ("Visualizing the chain rule and product rule", "chain rule", True),
            ("Product, Quotient & Chain Rules", "chain rule", True),
            ("Integration of 1/(x²+a²) | Class 12", "integration of 1/(x^2+a^2)", True),
            ("CHAIN-RULE | Class 12 Maths", "chain rule", True),
            ("Product rule explained", "chain rule", False),
            ("The blockchain rulebook", "chain rule", False),  # "chain" must begin a word
            ("Derivatives (No Chain Rule)", "no chain rule", True),
            ("Class Notes: Chain Rule", "no chain rule", False),  # "no" is too short to go on
            ("Sets and Venn diagrams", "set", True),
            ("What is pH?", "ph", True),
            ("Photosynthesis", "ph", False),
            ("Pointers in C", "pointers in c", True),
            ("Pointers in C++", "pointers in c", False),
            ("Learn CPP in one video", "learn c++", True),
            ("Calculus III: the chain rule", "calc iii", True),
            ("Calculus 1: the chain rule, part III", "calc iii", False),  # not next to each other
            ("Derivatives of a Composite Function", "derivative composite", False),
            ("Derivatives of a Composite Function", "derivative ... composite", True),
            ("Derivatives of a Composite Function", "derivative … composite", True),
            ("Composite functions: derivatives", "derivative ... composite", False),  # the other way round
            ("अवकलन का श्रृंखला नियम", "श्रृंखला नियम", True),
            ("श्रृंखला\u200d नियम", "श्रृंखला नियम", True),  # with an invisible joiner
            ("\u26d3\ufe0fChain Rule", "chain rule", True),  # a chain emoji, with an invisible mark at its end
            ("श्रेणी नियम", "श्रृंखला नियम", False),
            ("", "chain rule", False),
        ):
            with self.subTest(title):
                self.assertEqual(mentions_any(title, ["something else", name]), expected)

    def test_text_is_made_safe_to_print(self):
        self.assertEqual(printable("Red \x1b[31malert\x1b[0m\r\n\tnext\u202eline", 80),
                         "Red [31malert[0m nextline")
        self.assertEqual(printable("श्रृं\u200dखला", 80), "श्रृं\u200dखला")
        self.assertEqual(printable("one two three", 9), "one two…")
