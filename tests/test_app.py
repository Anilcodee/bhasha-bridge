"""Scaffold boundary checks. No network, clinical data, or model dependencies."""

import unittest
from html.parser import HTMLParser

from bhasha_bridge import create_app
from bhasha_bridge.contracts import (
    Direction,
    Language,
    ProviderUnavailableError,
    UnconfiguredTranslator,
)


class ShellParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.disabled_fieldset = False
        self.scripts = []
        self.stylesheets = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "fieldset" and "disabled" in attrs:
            self.disabled_fieldset = True
        if tag == "script":
            self.scripts.append(attrs)
        if tag == "link" and attrs.get("rel") == "stylesheet":
            self.stylesheets.append(attrs["href"])


class ScaffoldTests(unittest.TestCase):
    def setUp(self):
        self.client = create_app({"TESTING": True}).test_client()

    def test_shell_discloses_unavailable_inference_and_disables_controls(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn("Speech and translation are unavailable", html)
        parser = ShellParser()
        parser.feed(html)
        self.assertTrue(parser.disabled_fieldset)
        self.assertEqual(parser.scripts, [])
        self.assertEqual(len(parser.stylesheets), 1)
        with self.client.get(parser.stylesheets[0]) as stylesheet:
            self.assertEqual(stylesheet.status_code, 200)

    def test_web_health_does_not_claim_inference_readiness(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json["inference_ready"])
        self.assertEqual(response.json["stage"], "scaffold")
        self.assertTrue(all(v == "unconfigured" for v in response.json["providers"].values()))

    def test_no_speech_endpoint_can_bypass_future_confirmation(self):
        self.assertEqual(self.client.post("/api/synthesize", json={"text": "test"}).status_code, 404)

    def test_unconfigured_translation_fails_in_both_directions(self):
        for source, target in ((Language.HINDI, Language.KANNADA), (Language.KANNADA, Language.HINDI)):
            with self.subTest(source=source), self.assertRaises(ProviderUnavailableError):
                UnconfiguredTranslator().translate("test", Direction(source, target))

    def test_directions_reject_same_or_unsupported_languages(self):
        for source, target in ((Language.HINDI, Language.HINDI), ("en", Language.KANNADA)):
            with self.subTest(source=source), self.assertRaises(ValueError):
                Direction(source, target)


if __name__ == "__main__":
    unittest.main()
