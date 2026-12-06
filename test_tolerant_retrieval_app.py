import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


class TolerantRetrievalTests(unittest.TestCase):
    def test_integrated_workflow(self):
        documents = [dict(doc_id=1, filename="a.txt", text="power converter computing",
                          category="test", format=".txt", size_bytes=25, characters=25, words=3)]
        with patch("document_loader.load_dataset", return_value=(documents, [])):
            app = AppTest.from_file("app.py").run()

            def click(label):
                next(button for button in app.button if button.label == label).click().run()
                self.assertFalse(app.exception, str(app.exception))

            click("Load Dataset")
            self.assertEqual(len(app.tabs), 8)
            self.assertEqual(app.tabs[-1].label, "Tolerant Retrieval")
            click("Build K-gram Index")
            click("Search wildcards")
            self.assertEqual(app.session_state["tolerant_data"]["wildcard"]["document_ids"], [1])
            next(field for field in app.text_input if field.label == "Potential misspelling").set_value("converer")
            click("Find corrections")
            click("Retrieve selected correction")
            self.assertEqual(app.session_state["tolerant_data"]["corrected"][1]["document_ids"], [1])
            click("Run Tolerant Retrieval Experiments")
            self.assertEqual(len(app.session_state["tolerant_data"]["experiments"][0]), 10)
            self.assertGreaterEqual(len(app.get("download_button")), 4)
