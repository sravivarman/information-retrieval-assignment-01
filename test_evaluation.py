"""Controlled tests: python -m unittest -v test_evaluation"""
import unittest
from evaluation import retrieval_metrics, preprocessing_configurations, validate_benchmark


class EvaluationTests(unittest.TestCase):
    def test_known_ranking(self):
        m = retrieval_metrics([1, 2, 3, 4], [1, 3, 5])
        self.assertAlmostEqual(m['precision'], 0.5)
        self.assertAlmostEqual(m['recall'], 2/3)
        self.assertAlmostEqual(m['f1'], 4/7)
        self.assertAlmostEqual(m['precision_at_5'], 0.4)
        self.assertAlmostEqual(m['precision_at_10'], 0.2)
        self.assertAlmostEqual(m['average_precision'], 5/9)
        self.assertEqual((m['true_positives'], m['false_positives'], m['false_negatives']), (2, 2, 1))

    def test_perfect(self):
        m = retrieval_metrics([1, 2], [1, 2])
        for key in ('precision', 'recall', 'f1', 'average_precision'):
            self.assertEqual(m[key], 1)

    def test_empty_results(self):
        m = retrieval_metrics([], [1])
        self.assertEqual(m['f1'], 0)
        self.assertEqual(m['average_precision'], 0)
        self.assertEqual(m['false_negatives'], 1)

    def test_no_overlap(self):
        self.assertEqual(retrieval_metrics([2], [1])['recall'], 0)

    def test_duplicates(self):
        self.assertEqual(retrieval_metrics([1, 1, 2], [1])['precision'], 0.5)

    def test_no_relevance(self):
        with self.assertRaises(ValueError):
            retrieval_metrics([1], [])

    def test_configs(self):
        configs = preprocessing_configurations()
        self.assertEqual([c[0] for c in configs], [f'E{i:02}' for i in range(1, 9)])
        self.assertEqual(configs[4][2]['morphology'], 'stemming')
        self.assertEqual(configs[5][2]['morphology'], 'lemmatization')
        self.assertTrue(configs[7][2]['numeric_removal'])

    def test_benchmark(self):
        docs = [{'doc_id': 1}, {'doc_id': 2}]
        q = dict(query_id='Q01', query='power', relevant_ids=[1], judged_ids=[1, 2])
        validate_benchmark(docs, [q])
        with self.assertRaises(ValueError):
            validate_benchmark(docs, [dict(q, judged_ids=[1])])
        with self.assertRaises(ValueError):
            validate_benchmark(docs, [dict(q, relevant_ids=[3])])


if __name__ == '__main__':
    unittest.main()
