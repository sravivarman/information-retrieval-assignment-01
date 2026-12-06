"""Relevance-based evaluation of preprocessing configurations."""
from statistics import mean
from time import perf_counter


def retrieval_metrics(retrieved_ids, relevant_ids):
    """Binary relevance metrics; AP denominator includes all relevant documents.

    Precision@k uses k as denominator even when fewer results are returned.
    Repeated document IDs are removed, retaining the first occurrence.
    """
    ranked = list(dict.fromkeys(retrieved_ids))
    relevant = set(relevant_ids)
    if not relevant:
        raise ValueError('At least one verified relevant document is required.')
    hits = len(set(ranked) & relevant)
    precision = hits / len(ranked) if ranked else 0.0
    recall = hits / len(relevant)
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    running_hits = 0
    ap_sum = 0.0
    for rank, doc_id in enumerate(ranked, 1):
        if doc_id in relevant:
            running_hits += 1
            ap_sum += running_hits / rank
    return {
        'precision': precision, 'recall': recall, 'f1': f1,
        'precision_at_5': len(set(ranked[:5]) & relevant) / 5,
        'precision_at_10': len(set(ranked[:10]) & relevant) / 10,
        'average_precision': ap_sum / len(relevant),
        'true_positives': hits, 'false_positives': len(ranked) - hits,
        'false_negatives': len(relevant) - hits,
        'retrieved_count': len(ranked), 'relevant_count': len(relevant),
    }


def preprocessing_configurations():
    """Return independent copies of the eight experimental configurations."""
    base = dict(lowercase=True, stopword_removal=True, hyphen_mode='split',
                numeric_removal=False, morphology='none')
    return [
        ('E01', 'Baseline', dict(base, lowercase=False, stopword_removal=False, hyphen_mode='preserve')),
        ('E02', 'Lowercase', dict(base, stopword_removal=False, hyphen_mode='preserve')),
        ('E03', 'Stop-word removal', dict(base, hyphen_mode='preserve')),
        ('E04', 'Hyphen splitting', dict(base)),
        ('E05', 'Porter stemming', dict(base, morphology='stemming')),
        ('E06', 'WordNet lemmatization', dict(base, morphology='lemmatization')),
        ('E07', 'Hyphen merging', dict(base, hyphen_mode='merge')),
        ('E08', 'Numerical removal', dict(base, numeric_removal=True)),
    ]


def validate_benchmark(documents, queries):
    """Require explicit, complete judgments for the currently loaded collection.

    Each query contains query_id, query, relevant_ids and judged_ids.
    All documents must be judged; unjudged documents cannot silently become irrelevant.
    """
    ids = {d['doc_id'] for d in documents}
    if not ids or len(ids) != len(documents):
        raise ValueError('Collection must contain unique document IDs.')
    if not queries:
        raise ValueError('No benchmark queries supplied.')
    seen = set()
    for q in queries:
        key = q['query_id']
        if key in seen or not isinstance(q['query'], str) or not q['query'].strip():
            raise ValueError(f'Invalid or duplicate query: {key}')
        seen.add(key)
        relevant = set(q['relevant_ids'])
        judged = set(q['judged_ids'])
        if judged != ids or not relevant or not relevant <= judged:
            raise ValueError(f'{key}: requires judgments for every document and at least one relevant document.')


def run_evaluation(documents, queries, mode='AND', progress=None):
    """Run all eight configurations with fixed queries and relevance judgments.

    Returns summary and query-level rows. Times are single-run, cache-dependent
    measurements, not controlled cold-cache benchmarks. Progress is optional.
    """
    from preprocessing import preprocess_corpus
    from inverted_index import build_inverted_index, search

    validate_benchmark(documents, queries)
    mode = mode.upper()
    if mode not in {'AND', 'OR'}:
        raise ValueError('Mode must be AND or OR.')
    summaries, details = [], []
    configs = preprocessing_configurations()
    for i, (code, name, options) in enumerate(configs):
        start = perf_counter()
        processed = preprocess_corpus(documents, **options)
        index_result = build_inverted_index(processed['documents'])
        rows = []
        for q in queries:
            result = search(index_result['index'], q['query'], options, mode)
            metrics = retrieval_metrics(result['document_ids'], q['relevant_ids'])
            row = dict(configuration=code, method=name, query_id=q['query_id'],
                       query=q['query'], mode=mode, processed_query=result['query_tokens'],
                       retrieved_ids=result['document_ids'], relevant_ids=sorted(set(q['relevant_ids'])),
                       query_preprocessing_ms=result['preprocessing_time'] * 1000,
                       retrieval_ms=result['retrieval_time'] * 1000,
                       total_search_ms=result['total_search_time'] * 1000, **metrics)
            rows.append(row)
        details.extend(rows)
        summary = dict(configuration=code, method=name, mode=mode, query_count=len(rows),
                       tokens=processed['processed_tokens'], vocabulary=processed['processed_vocabulary'],
                       token_reduction=processed['token_reduction'],
                       vocabulary_reduction=processed['vocabulary_reduction'],
                       preprocessing_seconds=processed['processing_time'],
                       index_seconds=index_result['construction_time'],
                       total_postings=index_result['total_postings'])
        for key in ('precision', 'recall', 'f1', 'precision_at_5', 'precision_at_10',
                    'average_precision', 'query_preprocessing_ms', 'retrieval_ms', 'total_search_ms'):
            summary['map' if key == 'average_precision' else 'mean_' + key] = mean(r[key] for r in rows)
        summary['experiment_seconds'] = perf_counter() - start
        summaries.append(summary)
        if progress is not None:
            progress(i + 1, len(configs))
    return {'summary': summaries, 'details': details}
