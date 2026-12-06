"""Streamlit AppTest integration over the actual dataset."""
import os
import unittest
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from document_loader import load_dataset
from phrase_retrieval import index_statistics


class PhraseAppTests(unittest.TestCase):
    def test_full_corpus_workflow(self):
        root = Path(__file__).resolve().parent
        dataset = Path(os.environ.get('IR_DATASET_PATH', root/'dataset'))
        # Real loader; only its default path is made independent of test cwd.
        original_loader = load_dataset
        with patch('document_loader.load_dataset', side_effect=lambda: original_loader(dataset)):
            at = AppTest.from_file(str(root/'app.py'), default_timeout=120).run()
            self.assertFalse(at.exception)
            self.assertEqual(at.metric[0].value, '0')
            def click(label):
                next(b for b in at.button if b.label == label).click().run(timeout=120)
                self.assertFalse(at.exception, str(at.exception))
            click('Load Dataset')
            self.assertEqual(len(at.session_state['documents']), 65)
            self.assertEqual(at.session_state['errors'], [])
            self.assertEqual([t.label for t in at.tabs], [
                'Document Inventory', 'Document Viewer', 'Text Preprocessing',
                'Inverted Index & Retrieval', 'Retrieval Evaluation', 'Phrase Retrieval',
                'Dictionary Search', 'Tolerant Retrieval'])
            click('Build Phrase Indexes')
            idx = at.session_state['phrase_indexes']
            stats = index_statistics(idx)
            self.assertEqual(stats['document_count'], 65)
            self.assertEqual(stats['phrase_token_count'], 818000)
            self.assertEqual(stats['stored_positions'], 818000)
            # The displayed statistics are actual index counts.
            self.assertTrue(any('Dictionary entries' in df.value.columns and
                                list(df.value['Dictionary entries']) ==
                                [stats['biword_vocabulary'], stats['positional_vocabulary']]
                                for df in at.dataframe))
            def search(query):
                at.text_input(key='phrase_query').set_value(query)
                click('Compare Phrase Retrieval')
            search('power electronic converters')
            _, result = at.session_state['phrase_results']
            self.assertEqual(result['positional'], result['direct'])
            self.assertTrue(result['direct'])
            self.assertTrue(any(s.value.startswith('Positional matches') for s in at.success))
            search('')
            self.assertIsNone(at.session_state['phrase_results'])
            self.assertTrue(any('at least one' in w.value for w in at.warning))
            search('xyznonexistent phrase')
            self.assertEqual(at.session_state['phrase_results'][1]['direct'], {})
            search('power')
            self.assertTrue(at.session_state['phrase_results'][1]['direct'])
            click('Find an actual biword false-positive example')
            click('Compare Phrase Retrieval')
            self.assertTrue(at.session_state['phrase_results'][1]['false_positives'])
            self.assertTrue(any('biword false positive(s)' in w.value for w in at.warning))
            click('Run All Phrase Experiments')
            analysis = at.session_state['phrase_analysis']
            rows, timings = analysis['experiments'], analysis['timings']
            self.assertEqual(len(rows), 10)
            self.assertEqual(len(timings), 33)
            self.assertEqual(len(analysis['false_positive_examples']), 3)
            self.assertTrue(any(t['operation'] == 'construction' for t in timings))
            self.assertEqual(rows[-1]['biword_false_negatives'], 0)
            self.assertTrue(any(len(df.value) == 10 and 'experiment' in df.value.columns
                                for df in at.dataframe))
            export = [button for button in at.get('download_button')
                      if button.proto.label == 'Download phrase experiments CSV']
            self.assertEqual(len(export), 1)
            self.assertEqual(export[0].proto.label, 'Download phrase experiments CSV')
            import pandas as pd
            from io import StringIO
            self.assertEqual(len(pd.read_csv(StringIO(pd.DataFrame(rows).to_csv(index=False)))), 10)
            # Content change under stable IDs must invalidate both indexes and results.
            docs = [dict(d) for d in at.session_state['documents']]
            docs[0]['text'] += ' changed corpus content'
            at.session_state['documents'] = docs
            at.run(timeout=120)
            self.assertFalse(at.exception)
            self.assertIsNone(at.session_state['phrase_indexes'])
            self.assertIsNone(at.session_state['phrase_results'])
            self.assertIsNone(at.session_state.get('phrase_analysis'))
            click('Build Phrase Indexes')
            # Real reload, even when IDs/filenames are unchanged, clears dependencies.
            click('Load Dataset')
            self.assertIsNone(at.session_state['phrase_indexes'])
            self.assertIsNone(at.session_state['phrase_results'])
            click('Build Phrase Indexes')
            click('Clear Dataset')
            self.assertEqual(at.session_state['documents'], [])
            self.assertFalse(any(k.startswith('phrase_') for k in at.session_state.keys()))
            self.assertIsNone(at.session_state['preprocessing_result'])
            self.assertIsNone(at.session_state['inverted_index_result'])
            self.assertIsNone(at.session_state['retrieval_result'])
            # Empty upload path exercises the upload-processing reset without file-picker support.
            next(r for r in at.radio if r.label == 'Document source').set_value('Upload Documents').run()
            click('Process Uploaded Documents')
            self.assertEqual(at.session_state['documents'], [])


if __name__ == '__main__':
    unittest.main()
