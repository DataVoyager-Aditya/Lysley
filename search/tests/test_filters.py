import unittest
from types import SimpleNamespace

from filters import for_school, why_not


def concept(language):
    names = {"en": ["chain rule"], "hi": ["chain rule", "श्रृंखला नियम"]}[language]
    return SimpleNamespace(language=language, names=names, not_about=["probability", "backpropagation"])


GOOD = {
    "title": "The chain rule", "channel_id": "UC1", "channel": "Teacher", "language": "",
    "seconds": 600, "live": False, "public": True, "embeddable": True, "made_for_kids": False,
    "age_restricted": False, "plays_here": True,
}


class ForSchool(unittest.TestCase):
    def test_titles_with_a_class_or_a_school_exam(self):
        for title in ("Chain Rule | Class 12 Maths", "CHAIN RULE CLASS XII CBSE", "Std 11 physics", "Grade 9: forces", "10th maths", "Class-11 Chemistry",
                      "11th Class Maths", "Year 12 calculus", "AP Calc AB: chain rule", "A-level maths", "IIT JEE Mains 2026", "JEE2027 derivatives",
                      "NEET biology", "NCERT solutions", "GCSE chemistry", "IB Physics HL", "SAT Math tricks", "Board exam revision", "High School Calculus",
                      "Chain Rule #class12maths #cbseclass12 #jeemains", "Chain Rule | HSC Maharashtra Board | MHT CET", "कक्षा 12 गणित",
                      "कक्षा १२ गणित", "१२वीं गणित", "चेन रूल | 12वीं गणित", "chain rule | कक्षा12वीं गणित", "श्रृंखला नियम, बारहवीं गणित", "चेन रूल | सीबीएसई",
                      "चेन रूल | जेईई मेन", "Chain Rule | 12th", "XII Maths", "Chain Rule | Plus Two Maths Kerala",
                      "Fractions | 5th Grade Math", "Eighth Grade Science", "Middle School Physics", "Photosynthesis | KS3 Biology", "Year 6 SATs maths",
                      "AP Psychology Unit 1", "AP US History", "#12thmaths", "#jeemains2025", "#neetbiology", "Boards 2025 Maths", "Class Twelve Physics",
                      "सातवीं कक्षा विज्ञान", "कक्षा दस गणित", "दसवी गणित", "बारहवी भौतिकी"):
            self.assertTrue(for_school(title), title)

    def test_other_titles(self):
        for title in ("The chain rule", "Calculus 1, lecture 12", "MIT 18.01 lecture 9", "The 7th derivative of sin x", "The 10th Amendment",
                      "Finding the 6th roots of unity", "Classes in Python", "Class methods in Python", "Graded homework", "Saturday maths", "What is a level curve?",
                      "OS-level virtualization", "Banerjee: derivatives explained", "Section 10.2 Chain rule", "How a circuit board is made", "Chain rule in 12 minutes", "Year in review", "Neetcode 150", "Class 101", "Arduino boards explained",
                      "पाइथन में क्लास और ऑब्जेक्ट", "12वीं शताब्दी का भारत", "आठवीं सदी का भारत", "बोर की पहली कक्षा की त्रिज्या",
                      "AP Automation in SAP", "ACT Therapy Explained", "Year 2 medical student", "How many sats are in one bitcoin?", "First class functions",
                      "उपग्रह की कक्षा और कक्षीय वेग"):  # a class in Python, and the orbit of a satellite
            self.assertFalse(for_school(title), title)


class WhyNot(unittest.TestCase):
    def test_videos_that_pass(self):
        for language, changes in (
            ("en", {}),
            ("en", {"language": "en"}),
            ("en", {"seconds": 45}),
            ("en", {"seconds": 12 * 60 * 60}),  # no lesson is too long. The AI finds the right minutes
            ("en", {"title": "Chain rule: d/dx sin(θ²) = ?"}),
            ("en", {"title": "CHAIN RULE (class 12, in Hindi and English)"}),
            ("en", {"title": "Chain rule in Hindi", "language": "en"}),  # trust what the owner said
            ("hi", {"title": "Chain rule in Hindi | class 12"}),
            ("hi", {"title": "अवकलन का श्रृंखला नियम"}),
            ("hi", {"title": "Chain rule | class 12 English Medium"}),
            ("en", {"channel": "Khan Maths Academy"}),
        ):
            with self.subTest(changes, language=language):
                self.assertIsNone(why_not({**GOOD, **changes}, concept(language)))

    def test_each_reason(self):
        for reason, language, changes in (
            ("not public", "en", {"public": False}),
            ("embedding", "en", {"embeddable": False}),
            ("blocked in India", "en", {"plays_here": False}),
            ("live stream", "en", {"live": True, "seconds": 0}),
            ("adults only", "en", {"age_restricted": True}),
            ("made for kids", "en", {"made_for_kids": True}),
            ("doesn't name", "en", {"title": "The product rule"}),
            ("something else", "en", {"title": "Chain rule of Probability"}),
            ("another language", "en", {"language": "hi"}),
            ("another language", "en", {"title": "Chain rule in Hindi"}),
            ("another language", "en", {"title": "Chain rule | श्रृंखला नियम"}),
            ("another language", "hi", {"title": "Chain rule in Tamil"}),
            ("another language", "hi", {"title": "Chain rule in English"}),
            ("another language", "hi", {"title": "Chain rule சங்கிலி விதி"}),
            ("ask its teacher", "en", {"channel": "Khan Academy India - English"}),
            ("ask its teacher", "en", {"channel": "khanacademymedicine"}),
            ("ask its teacher", "en", {"channel": "NPTEL IIT Guwahati"}),
            ("ask its teacher", "en", {"channel": "IIT Kanpur July 2018"}),
        ):
            with self.subTest(changes, language=language):
                self.assertIn(reason, why_not({**GOOD, **changes}, concept(language)) or "it passed")
        self.assertIn("deleted", why_not(None, concept("en")))
