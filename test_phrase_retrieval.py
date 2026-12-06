"""Controlled, independently specified phrase retrieval tests."""
import random
import unittest
from phrase_retrieval import (build_phrase_indexes, phrase_tokens, biword_search,
                              positional_search, direct_search, compare_phrase,
                              discover_false_positives, index_statistics,
                              false_positive_evidence, run_phrase_experiments,
                              analyze_phrases, validate_phrase_indexes)


class PhraseTests(unittest.TestCase):
    def setUp(self):
        texts = ['power electronic converters',
                 'power electronic systems electronic converters',
                 'a a a b of the 50 Hz GRID-forming inverter', 'solo',
                 'tail', 'head', '']
        self.docs = [dict(doc_id=i, filename=f'{i}.txt', text=s)
                     for i, s in enumerate(texts, 1)]
        self.idx = build_phrase_indexes(self.docs)

    def test_required_false_positive(self):
        r = compare_phrase(self.idx, 'power electronic converters')
        self.assertEqual(r['biword'], [1, 2])
        self.assertEqual(r['positional'], {1: [0]})
        self.assertEqual(r['direct'], {1: [0]})
        self.assertEqual(r['biword_scores']['Precision'], .5)
        self.assertEqual(r['biword_scores']['F1'], 2/3)

    def test_biword_postings(self):
        self.assertEqual(self.idx['biword'][('power', 'electronic')], {1, 2})
        self.assertEqual(self.idx['biword'][('a', 'a')], {3})

    def test_positional_postings(self):
        self.assertEqual(self.idx['positional']['electronic'], {1: [1], 2: [1, 3]})

    def test_single_term(self):
        r = compare_phrase(self.idx, 'solo')
        self.assertEqual(r['biword'], [4])
        self.assertEqual(r['positional'], {4: [0]})
        self.assertEqual(r['direct'], {4: [0]})
        with self.assertRaises(ValueError):
            biword_search(self.idx['biword'], ['solo'])

    def test_two_words(self):
        self.assertEqual(compare_phrase(self.idx, 'electronic converters')['direct'], {1: [1], 2: [3]})

    def test_multiword(self):
        self.assertEqual(compare_phrase(self.idx, 'systems electronic converters')['positional'], {2: [2]})

    def test_repeated_terms(self):
        r = compare_phrase(self.idx, 'a a a')
        self.assertEqual(r['positional'], {3: [0]})
        self.assertEqual(r['direct'], {3: [0]})
        self.assertEqual(compare_phrase(self.idx, 'a a')['positional'], {3: [0, 1]})

    def test_case(self):
        self.assertEqual(compare_phrase(self.idx, 'POWER Electronic CONVERTERS')['direct'], {1: [0]})

    def test_hyphen(self):
        self.assertEqual(phrase_tokens('GRID-forming inverter'), ['grid-forming', 'inverter'])
        self.assertEqual(compare_phrase(self.idx, 'grid-forming inverter')['positional'], {3: [8]})

    def test_numbers(self):
        self.assertEqual(compare_phrase(self.idx, '50 Hz')['positional'], {3: [6]})

    def test_stopwords(self):
        self.assertEqual(compare_phrase(self.idx, 'of the')['positional'], {3: [4]})

    def test_empty(self):
        for query in ['', '!!!']:
            with self.assertRaises(ValueError):
                compare_phrase(self.idx, query)
        self.assertEqual(direct_search(self.idx['sequences'], []), {})
        self.assertEqual(positional_search(self.idx['positional'], []), {})
        self.assertEqual(biword_search(self.idx['biword'], []), set())

    def test_unknown(self):
        r = compare_phrase(self.idx, 'unknown phrase')
        self.assertEqual(r['biword'], [])
        self.assertEqual(r['positional'], {})
        self.assertIsNone(r['positional_scores']['Precision'])
        self.assertIsNone(r['positional_scores']['Recall'])
        self.assertIsNone(r['positional_scores']['F1'])

    def test_document_boundaries(self):
        self.assertEqual(compare_phrase(self.idx, 'tail head')['direct'], {})
        self.assertEqual(compare_phrase(self.idx, 'tail head')['positional'], {})
        self.assertEqual(compare_phrase(self.idx, 'tail head')['biword'], [])

    def test_discovery_and_evidence(self):
        found = discover_false_positives(self.idx)
        self.assertTrue(found)
        for example in found:
            r = compare_phrase(self.idx, example['query'])
            self.assertIn(example['doc_id'], r['false_positives'])
            evidence = false_positive_evidence(self.idx, self.docs, example)
            self.assertEqual(evidence['direct_phrase_positions'], [])
            self.assertTrue(all(p['positions'] for p in evidence['biword_evidence']))
        self.assertEqual(discover_false_positives(self.idx, limit=0), [])

    def test_counts(self):
        stats = index_statistics(self.idx)
        self.assertEqual(stats['stored_positions'], 21)
        self.assertEqual(stats['biword_occurrences'], 15)
        self.assertEqual(stats['document_count'], 7)

    def test_independent_random_reference(self):
        rng = random.Random(45)
        docs = [dict(doc_id=i, text=' '.join(rng.choices('abc', k=25))) for i in range(8)]
        idx = build_phrase_indexes(docs)
        # String-window oracle is separate from both retrieval implementations.
        for _ in range(80):
            query = rng.choices('abc', k=rng.randint(1, 5))
            oracle = {}
            for d in docs:
                words = d['text'].split()
                starts = [i for i in range(len(words)-len(query)+1)
                          if ' '.join(words[i:i+len(query)]) == ' '.join(query)]
                if starts:
                    oracle[d['doc_id']] = starts
            self.assertEqual(positional_search(idx['positional'], query), oracle)
            self.assertEqual(direct_search(idx['sequences'], query), oracle)
            self.assertTrue(set(oracle) <= biword_search(idx['biword'], query, idx['positional']))

    def test_batch_experiments(self):
        rows, timings = run_phrase_experiments(self.idx, repetitions=2)
        self.assertEqual(len(rows), 10)
        self.assertEqual(len(timings), 30)
        self.assertTrue(all(t['repetitions'] == 2 for t in timings))

    def test_integrated_analysis(self):
        result = analyze_phrases(self.docs, self.idx, repetitions=2, construction_repetitions=2)
        self.assertEqual(result['statistics']['stored_positions'], 21)
        self.assertEqual(len(result['experiments']), 10)
        self.assertEqual(len(result['timings']), 33)
        self.assertTrue(result['false_positive_examples'])
        self.assertTrue(all(t['repetitions'] == 2 for t in result['timings']))

    def test_consistency_rejects_corrupt_postings(self):
        self.idx['biword'][('power', 'electronic')].add(7)
        with self.assertRaises(ValueError):
            validate_phrase_indexes(self.idx)


if __name__ == '__main__':
    unittest.main()
