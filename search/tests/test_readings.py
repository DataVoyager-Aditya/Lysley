"""Written-source discovery, ranking and exact-section links without network access."""

import unittest
from unittest import mock

from reading_routes import ROUTES
from readings import ReadingFinder, Section, _concept_query, _publisher_url
from sarvam import SarvamError
from web import WebError


def select_route(prism, route):
    prism.choose.return_value = {name: float(name == route) for name in ROUTES}


class Cache:
    def __init__(self):
        self.data = {}

    def get(self, key):
        return self.data.get(key)

    def put(self, entries):
        self.data.update(entries)


class Online:
    def __init__(self):
        self.requests = []

    def get_json(self, url, params, headers=None):
        self.requests.append(url)
        if "wikipedia.org" in url:
            if params["action"] == "query":
                return {"query": {"search": [{"pageid": 11, "title": "Sewing machine"}]}}
            return {"parse": {"title": "Sewing machine", "sections": [
                {"line": "History", "anchor": "History"}, {"line": "Needle setup", "anchor": "Needle_setup"},
                {"line": "References", "anchor": "References"}],
                "text": {"*": "<h2>History</h2><p>History of the machinery.</p><h2>Needle setup</h2><p>Set up the needle and thread path.</p>"}}}
        if "www.ebi.ac.uk" in url:
            return {"resultList": {"result": [
                {"pmcid": "PMC200", "title": "Needle setup", "journalTitle": "Journal of Textiles"},
                {"pmcid": "PMC300", "title": "Retracted tutorial", "journalTitle": "Journal of Textiles",
                 "pubTypeList": {"pubType": ["Retracted Publication"]}}]}}
        if "api.search.brave.com" in url:
            return {"web": {"results": [{"url": "https://extension.usu.edu/sewing?tracking=1"},
                                         {"url": "https://unknown.example/tutorial"}]}}
        if "api.crossref.org" in url:
            self.crossref_filter = params["filter"]
            return {"message": {"items": [
                {"DOI": "10.1234/evaluation", "title": ["An introduction to model evaluation"],
                 "container-title": ["Open Computing"], "license": [{"URL": "https://creativecommons.org/licenses/by/4.0/"}],
                 "abstract": "<p>Evaluation separates independent test data from training.</p>"},
                {"DOI": "10.1234/closed", "title": ["Closed paper"], "container-title": ["A journal"],
                 "abstract": "This result is not openly licensed.",
                 "license": [{"URL": "https://publisher.example/closed"}]}
            ]}}
        return {}

    def get_text(self, url, accept, limit=None):
        self.requests.append(url)
        if url.endswith("PMC200/fullTextXML"):
            return "<article><body><sec><title>Equipment setup</title><p>Choose the correct needle.</p></sec></body></article>"
        if url == "https://extension.usu.edu/sewing":
            return '<title>Sewing lesson</title><section id="needle"><h2>Threading the needle</h2><p>Set the machine up and follow the thread path.</p></section>'
        if url == "https://docs.python.org/3/tutorial/index.html":
            return '<title>The Python Tutorial</title><a href="controlflow.html#for-statements">for Statements</a><a href="https://unknown.example">Python loop</a>'
        if url == "https://docs.python.org/3/tutorial/controlflow.html":
            return '<title>More Control Flow Tools</title><section id="for-statements"><h2>for Statements</h2><p>Iterate over the items of a sequence.</p></section>'
        if url == "https://extension.usu.edu/yardandgarden/":
            return '<title>Yard and Garden</title><a href="/yardandgarden/research/tomatoes">Growing tomatoes</a>'
        if url == "https://extension.usu.edu/yardandgarden/research/tomatoes":
            return '<title>Growing Tomatoes</title><h2 id="transplanting">Transplanting tomatoes</h2><p>Choose a suitable site for the seedlings.</p>'
        raise WebError(f"No fixture for {url}", status=404)


class Readings(unittest.TestCase):
    def test_python_lesson_excludes_a_java_example_even_in_a_relevant_article(self):
        finder = ReadingFinder(Cache(), online=Online(), brain=mock.Mock())
        prism = mock.Mock()
        select_route(prism, "general")
        sections = [Section("Dictionaries", "Wikibooks", name, "https://en.wikibooks.org/wiki/Maps#" + name,
                            "book", "en", "Create a dictionary to count occurrences.") for name in ("Java", "Python")]
        prism.chances.side_effect = lambda _, questions: dict.fromkeys(questions, .9)
        with mock.patch.object(finder, "wiki", return_value=sections):
            selected = finder.match(prism, "Python", "Count occurrences with a dictionary", "Count words", "en",
                                    [], "beginner", "examples", "dictionary")
        self.assertEqual(selected.heading, "Python")
        self.assertEqual(len(prism.chances.call_args.args[1]), 1)

    def test_final_pass_can_reject_a_high_score_for_an_unrelated_section(self):
        prism, brain = mock.Mock(), mock.Mock()
        select_route(prism, "general")
        prism.chances.side_effect = lambda _, questions: dict.fromkeys(questions, .99)
        brain.think.return_value = ({"section": "none", "focus": ""}, "model")
        finder = ReadingFinder(Cache(), online=Online(), brain=brain)
        plan = {"page": "https://extension.usu.edu/sewing", "query": "needle setup"}
        self.assertIsNone(finder.find(prism, "Music", "Replace a turntable needle", "Read setup", "en", [], plan=plan))
        brain.think.assert_called_once()

    def test_plan_checks_real_sections_then_reviews_the_evidence_when_prism_is_unavailable(self):
        prism, brain = mock.Mock(), mock.Mock()
        select_route(prism, "general")
        prism.chances.side_effect = SarvamError("Unavailable")
        online = Online()
        plan = {"page": "https://extension.usu.edu/sewing", "query": "threading needle",
                "alternate": "sewing machine", "article": "", "need": "Follow the thread."}
        brain.think.return_value = ({"section": "1", "focus": "Trace the path of the thread."}, "model")
        finder = ReadingFinder(Cache(), online=online, brain=brain)
        reading = finder.find(prism, "Sewing", "Set up the needle", "Trace thread", "en", [], plan=plan)
        self.assertEqual(reading["url"], "https://extension.usu.edu/sewing#needle")
        self.assertEqual(reading["focus"], "Trace the path of the thread.")

    def test_unverified_url_cannot_become_a_reading(self):
        online = Online()
        finder = ReadingFinder(Cache(), online=online)
        prism = mock.Mock()
        select_route(prism, "general")
        prism.chances.side_effect = lambda _, questions: dict.fromkeys(questions, .01)
        plan = {"page": "https://untrusted.example/lesson", "query": "saturn rings"}
        self.assertIsNone(finder.find(prism, "Astronomy", "Saturn's rings", "Explain rings", "en", [], plan=plan))
        self.assertNotIn(plan["page"], online.requests)

    def test_concept_first_query_ignores_leading_example_instructions(self):
        self.assertEqual(_concept_query("Using a labeled example of a 6-strand rope, identify the anatomy of a wire rope"), "wire rope")
        self.assertEqual(_concept_query("Explain why an action potential propagates in one direction along an axon"), "action potential")

    def test_known_readings_for_audit_topics_cover_specific_subtopics(self):
        finder = ReadingFinder(Cache(), online=Online())
        prism = mock.Mock()
        for subject, goal, section in (
            ("Wire rope manufacturing", "Explain wire rope stranding and closing", "Closing"),
            ("System design", "Explain cache invalidation and eviction", "Solution"),
            ("Neural Networks", "Explain action potential propagation along an axon", "Propagation of the Action Potential"),
        ):
            with self.subTest(subject):
                reading = finder.find(prism, subject, goal, goal, "en", [])
                self.assertEqual(reading["section"], section)
        prism.chances.assert_not_called()

    def test_failed_query_model_does_not_prevent_deterministic_retry(self):
        brain = mock.Mock()
        brain.think.side_effect = SarvamError("No model available")
        finder = ReadingFinder(Cache(), brain=brain)
        source = Section("Example textbook", "University press", "Circular flow", "https://example.org/book", "book", "en")
        with mock.patch.object(finder, "match", side_effect=[None, source]) as match:
            reading = finder.find(mock.Mock(), "Economics", "Explain circular flow and the effect of spending", "Trace spending", "en", [])
        self.assertEqual(reading["section"], source.heading)
        self.assertEqual(match.call_count, 2)

    def test_course_topic_resolves_options_bridge_to_exchange_education(self):
        prism = mock.Mock()
        finder = ReadingFinder(Cache(), online=Online())
        result = finder.find(prism, "Practical Trading Simulation", "Scaling Options Quotes to Contract-Level Dollars",
                             "Find the premium per ounce and the call break-even.", "en", [],
                             topic="Gold Indexing with Futures and Options")
        self.assertEqual(result["section"], "Call and put break-even examples")
        self.assertTrue(result["url"].endswith("#page=9"))
        self.assertIn("gold/specs/options", result["related_readings"][0]["url"])
        prism.chances.assert_not_called()

    def test_reference_signatures_are_sections_with_explanations_and_links(self):
        online = mock.Mock()
        online.get_text.return_value = ('<title>Built-in functions</title><dl><dt class="sig" id="zip"><code>zip</code>(iterables)</dt>'
                                        '<dd><p>Pair items drawn from separate iterables.</p></dd></dl>')
        url = "https://docs.python.org/3.14/library/functions.html"
        found = ReadingFinder(Cache(), online=online).sections_from_pages([url], "python zip iterables")
        self.assertEqual(found[0].url, url + "#zip")
        self.assertEqual(found[0].evidence, "Pair items drawn from separate iterables.")

    def test_publisher_accordion_title_is_a_searchable_section(self):
        online = mock.Mock()
        online.get_text.return_value = ('<title>Chip basics</title><div class="su-spoiler-title"><span></span>Types of semiconductors</div>'
                                        '<div><p>Logic and memory serve different tasks.</p></div>')
        url = "https://www.semiconductors.org/semiconductors-101/what-are-semiconductors/"
        found = ReadingFinder(Cache(), online=online).sections_from_pages([url], "semiconductor types")
        self.assertEqual([section.heading for section in found], ["Types of semiconductors"])
        self.assertEqual(found[0].evidence, "Logic and memory serve different tasks.")

    def test_official_section_survives_ranker_outage_when_its_text_matches(self):
        finder = ReadingFinder(Cache(), online=Online())
        prism = mock.Mock()
        select_route(prism, "science")
        prism.chances.side_effect = SarvamError("Service unavailable")
        title = "What are Semiconductors?"
        section = Section(title, "Semiconductor Industry Association", "Types of semiconductors",
                          "https://www.semiconductors.org/semiconductors-101/what-are-semiconductors/", "official", "en",
                          "Semiconductor categories include logic, memory and analog chips.")
        with mock.patch.object(finder, "catalog_sections", return_value=[section]):
            reading = finder.find(prism, "Semiconductors", "Types of semiconductors, logic and memory", "Compare chip types", "en", [])
        self.assertEqual(reading["section"], section.heading)
        self.assertNotIn("evidence", reading)

    def test_unmatched_lesson_retries_with_compact_terms_without_a_query_model(self):
        finder = ReadingFinder(Cache())
        section = Section("Chip basics", "Semiconductor Industry Association", "Types", "https://www.semiconductors.org/chips/", "official", "en")
        with mock.patch.object(finder, "match", side_effect=[None, section]) as match:
            reading = finder.find(mock.Mock(), "Semiconductor fundamentals", "Explain analog power chip categories and prices", "Chip types", "en", [])
        self.assertEqual(reading["section"], section.heading)
        self.assertEqual(match.call_args.args[-1], "semiconductor fundamentals analog power chip")

    def test_unmatched_capstone_retries_with_a_specific_search_and_reading_focus(self):
        brain, prism = mock.Mock(), mock.Mock()
        need = "Compare measured tensile strength with the unfilled control."
        brain.think.return_value = ({"targets": [{"query": "nanotube composite tensile strength", "need": need}]}, "model")
        finder = ReadingFinder(Cache(), brain=brain)
        section = Section("Nanotube composites", "Engineering journal", "Tensile results",
                          "https://doi.org/10.1234/composite", "research", "en")
        goal = "Apply the full skill chain to write a mini-report on nanomaterials."
        with mock.patch.object(finder, "match", side_effect=[None, section]) as match:
            result = finder.find(prism, "Nanotechnology", goal, goal, "en", ["Use measured evidence"])
        self.assertEqual(result, {**section.citation(), "focus": need})
        self.assertEqual(match.call_count, 2)
        self.assertEqual(match.call_args.args[2], need)
        self.assertEqual(match.call_args.args[-1], "nanotube composite tensile strength")

    def test_ranker_selects_verified_section_and_caches_only_the_citation(self):
        cache = Cache()
        finder = ReadingFinder(cache, "fake_key", Online())
        prism = mock.Mock()
        select_route(prism, "practical")
        prism.chances.side_effect = lambda text, questions: {
            key: .97 if "Threading the needle" in question else .87 if "Needle setup" in question else .4
            for key, question in questions.items()
        }
        args = (prism, "Sewing", "Set up the needle", "Follow the thread path", "en", ["Thread the needle"])
        reading = finder.find(*args)
        self.assertEqual(reading["url"], "https://extension.usu.edu/sewing#needle")
        self.assertEqual(reading["section"], "Threading the needle")
        self.assertEqual(reading["focus"], "Follow the thread path")
        self.assertNotIn("evidence", reading)
        prompts = prism.chances.call_args.args[1]
        self.assertGreaterEqual(len(prompts), 3)
        self.assertFalse(any("Retracted tutorial" in question for question in prompts.values()))
        self.assertEqual(finder.find(*args), reading)
        prism.chances.assert_called_once()

    def test_without_brave_still_ranks_wikipedia_and_papers(self):
        finder = ReadingFinder(Cache(), online=Online())
        prism = mock.Mock()
        select_route(prism, "health")
        prism.chances.side_effect = lambda _, questions: {key: .9 if "Equipment setup" in text else .4 for key, text in questions.items()}
        reading = finder.find(prism, "Sewing", "Choose a needle", "Understand needle sizes", "en", [])
        self.assertEqual(reading["kind"], "research")
        self.assertEqual(reading["section"], "Equipment setup")
        self.assertEqual(reading["url"], "https://europepmc.org/articles/PMC200")
        self.assertFalse(any("Retracted tutorial" in question for question in prism.chances.call_args.args[1].values()))

    def test_python_routes_to_its_official_docs_without_brave(self):
        online = Online()
        finder = ReadingFinder(Cache(), online=online)
        prism = mock.Mock()
        select_route(prism, "software")
        prism.chances.side_effect = lambda _, questions: {key: .95 if "for Statements" in text else .3 for key, text in questions.items()}
        reading = finder.find(prism, "Python", "Use a loop to iterate over a sequence", "Iterate over items", "en", [])
        self.assertEqual(reading["url"], "https://docs.python.org/3/tutorial/controlflow.html#for-statements")
        self.assertEqual(reading["publisher"], "Python documentation")
        self.assertFalse(any("www.ebi.ac.uk" in url or "unknown.example" in url for url in online.requests))

    def test_data_science_can_find_open_research_from_crossref(self):
        online = Online()
        finder = ReadingFinder(Cache(), online=online)
        prism = mock.Mock()
        select_route(prism, "data")
        prism.chances.side_effect = lambda _, questions: {key: .96 if "An introduction to model evaluation" in text else .3
                                                         for key, text in questions.items()}
        reading = finder.find(prism, "Machine learning", "Evaluate models on a test set", "Keep test data independent", "en", [])
        self.assertEqual(reading["url"], "https://doi.org/10.1234/evaluation")
        self.assertEqual(reading["section"], "Abstract")
        self.assertIn("has-update:false", online.crossref_filter)
        self.assertFalse(any("Closed paper" in question for question in prism.chances.call_args.args[1].values()))

    def test_practical_topic_reads_university_extension_without_a_search_key(self):
        online = Online()
        finder = ReadingFinder(Cache(), online=online)
        prism = mock.Mock()
        select_route(prism, "practical")
        prism.chances.side_effect = lambda _, questions: {key: .95 if "Transplanting tomatoes" in text else .3
                                                         for key, text in questions.items()}
        reading = finder.find(prism, "Gardening", "Transplant tomatoes into a garden", "Plant seedlings", "en", [])
        self.assertEqual(reading["url"], "https://extension.usu.edu/yardandgarden/research/tomatoes#transplanting")
        self.assertFalse(any("docs.python.org" in url or "api.search.brave.com" in url for url in online.requests))

    def test_publisher_urls_must_be_public_paths_on_vetted_hosts(self):
        self.assertIsNotNone(_publisher_url("https://www.oneusefulthing.org/p/ai-for-learning"))
        self.assertIsNone(_publisher_url("https://www.oneusefulthing.org/about"))
        self.assertIsNone(_publisher_url("https://www.oneusefulthing.org.example/p/topic"))
