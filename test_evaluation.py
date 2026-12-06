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


class PooledEvaluationTests(unittest.TestCase):
    def test_metrics_and_policy(self):
        from evaluation import pooled_metrics
        labels = {'1': 'Relevant', '2': 'Not relevant', '3': 'Relevant'}
        result = pooled_metrics([2, 2, 1], labels)
        for key, value in dict(p5=.2, p10=.1, recall10=.5, f1_10=1/6,
                               ap10=.25, rr10=.5).items():
            self.assertAlmostEqual(result[key], value)
        for ranked, judged in [([], {}), ([2], {'2': 'Not relevant'})]:
            row = pooled_metrics(ranked, judged)
            self.assertEqual((row['p5'], row['p10'], row['rr10']), (0, 0, 0))
            self.assertTrue(all(row[key] is None for key in ('recall10', 'f1_10', 'ap10')))
        with self.assertRaises(ValueError):
            pooled_metrics([99], labels)

    def test_build_and_score(self):
        from evaluation import build_pools, pool_membership, score_pools
        docs = [dict(doc_id=i, filename=str(i), text=text) for i, text in
                enumerate(('motor motor', 'motor control', 'control'), 1)]
        queries = [dict(query_id='query', query='motor'), dict(query_id='empty', query='xyzzy')]
        runs, performance = build_pools(docs, queries, repetitions=1)
        again, _ = build_pools(docs, queries, repetitions=1)
        self.assertEqual(runs, again)
        self.assertEqual((len(runs), len(performance)), (16, 8))
        pools = pool_membership(runs)
        self.assertEqual(pools['empty'], {})
        self.assertEqual(pools['query']['1'], {code: 1 for code, _, _ in preprocessing_configurations()})
        self.assertEqual(set(pools['query']), {'1', '2'})
        with self.assertRaises(ValueError):
            score_pools(runs, pools, {'query': {'1': 'Relevant'}})
        summary, details = score_pools(runs, pools,
                                       {'query': {'1': 'Relevant', '2': 'Not relevant'}})
        self.assertEqual(len(details), 16)
        self.assertTrue(all(r['map10'] == 1 and r['map10_queries'] == 1
                            and r['mrr10'] == .5 and r['mrr10_queries'] == 2 for r in summary))

    def test_persistence_and_import_validation(self):
        import json
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from evaluation import build_pools, pool_membership
        from evaluation_ui import decode_pool, pool_protocol, save_pool
        protocol = pool_protocol(['Q03'])
        docs = [dict(doc_id=1, filename='test', text='induction motor')]
        runs, _ = build_pools(docs, protocol['queries'], repetitions=1)
        data = dict(version=1, signature='test', protocol=protocol, runs=runs,
                    pools=pool_membership(runs), judgments={})
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'pool.json'
            save_pool(data, path)
            raw = path.read_bytes()
            self.assertEqual(decode_pool(raw, 'test', {1}), data)
            for malformed in (None, {}, [None], [{'configuration': 'unknown'}], [{'configuration': []}]):
                damaged = dict(data, performance=malformed)
                self.assertEqual(decode_pool(json.dumps(damaged), 'test', {1}), data)
            with self.assertRaises(ValueError):
                decode_pool(raw, 'other', {1})
            with self.assertRaises(ValueError):
                decode_pool(raw, 'test', {2})
            with self.assertRaises(ValueError):
                decode_pool('{', 'test', {1})
            data['protocol']['cutoff'] = 5
            with self.assertRaises(ValueError):
                decode_pool(json.dumps(data), 'test', {1})
