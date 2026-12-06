"""Integrated Streamlit dictionary tab workflow using a controlled corpus."""
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


class DictionaryAppTests(unittest.TestCase):
    def test_build_search_and_invalidation(self):
        docs = [dict(doc_id=1, filename='a.txt', text='power converter power',
                     category='test', format='.txt', size_bytes=10, characters=22, words=3),
                dict(doc_id=2, filename='b.txt', text='power electronic converter',
                     category='test', format='.txt', size_bytes=10, characters=27, words=3)]
        with patch('document_loader.load_dataset', side_effect=lambda: (docs, [])):
            at=AppTest.from_file('app.py',default_timeout=30).run()
            next(b for b in at.button if b.label=='Load Dataset').click().run()
            self.assertFalse(at.exception,str(at.exception))
            self.assertEqual([tab.label for tab in at.tabs][-2:],['Dictionary Search', 'Tolerant Retrieval'])
            at.select_slider(key='dictionary_degree').set_value(2).run()
            self.assertFalse(at.exception,str(at.exception))
            next(b for b in at.button if b.label=='Build BST and B-Tree').click().run()
            self.assertFalse(at.exception,str(at.exception))
            self.assertEqual(at.session_state['dictionary_trees']['statistics'][0]['key_count'],3)
            next(x for x in at.text_input if x.label == 'Search terms').set_value('power converter')
            next(b for b in at.button if b.label=='Search both dictionaries').click().run()
            self.assertFalse(at.exception,str(at.exception))
            self.assertTrue(any('match the existing retrieval' in s.value for s in at.success))
            self.assertEqual(at.session_state['dictionary_search_result'][2][0]['document_ids'],[1,2])
            at.select_slider(key='dictionary_repetitions').set_value(100)
            next(b for b in at.button if b.label=='Run All Dictionary Experiments').click().run(timeout=30)
            self.assertFalse(at.exception,str(at.exception))
            self.assertEqual(len(at.session_state['dictionary_experiments']['queries']),90)
            self.assertTrue(any(b.label=='Download query experiments CSV' for b in at.get('download_button')))
            changed=[dict(d) for d in docs]; changed[0]['text']+=' changed'
            at.session_state.documents=changed
            at.run()
            self.assertFalse(at.exception,str(at.exception))
            self.assertIsNone(at.session_state.get('dictionary_trees'))


if __name__ == '__main__': unittest.main()
