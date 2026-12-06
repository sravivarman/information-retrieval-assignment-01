"""Integrated assessment workflow using synthetic documents and session-only labels."""
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


class PooledEvaluationAppTests(unittest.TestCase):
    def test_assess_and_evaluate(self):
        documents = [dict(doc_id=i, filename=f'{i}.txt', text='induction motor',
                          category='test', format='.txt', size_bytes=15,
                          characters=15, words=2) for i in (1, 2)]
        with patch('document_loader.load_dataset', return_value=(documents, [])):
            app = AppTest.from_file('app.py', default_timeout=30).run()

            def click(label):
                next(b for b in app.button if b.label == label).click().run()
                self.assertFalse(app.exception, str(app.exception))

            click('Load Dataset')
            self.assertEqual(len(app.tabs), 8)
            next(r for r in app.radio if r.label == 'Evaluation workflow').set_value('Pooled Evaluation').run()
            click('Generate relevance pools')
            self.assertEqual(len(app.session_state.pool_data['runs']), 80)
            self.assertTrue(next(c for c in app.checkbox if c.label.startswith('Show pooled')).disabled)
            next(s for s in app.selectbox if s.label == 'Pooled query').set_value('Q03').run()
            self.assertTrue(app.get('progress'))
            click('Next pooled document')
            click('Relevant')
            click('Next unjudged pooled document')
            click('Not relevant')
            self.assertEqual(len(app.session_state.pool_data['judgments']['Q03']), 2)
            next(c for c in app.checkbox if c.label.startswith('Show pooled')).check().run()
            self.assertFalse(app.exception, str(app.exception))
            self.assertIn('Download pooled effectiveness', [b.label for b in app.get('download_button')])
