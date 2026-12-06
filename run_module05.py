"""Reproduce Module 5 local-PC evidence without changing the dataset."""
import argparse
import csv
import hashlib
import json
import platform
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter
from document_loader import load_dataset
from phrase_retrieval import (build_phrase_indexes, index_statistics,
                              discover_false_positives, false_positive_evidence,
                              run_phrase_experiments, positional_search, direct_search)


def save_csv(path, rows):
    with path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def fingerprint(root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob('*')) if p.is_file()}


def validate_indexes(idx):
    expected_pairs = defaultdict(set)
    expected_terms = defaultdict(dict)
    for doc_id, seq in idx['sequences'].items():
        local = defaultdict(list)
        for i, term in enumerate(seq):
            local[term].append(i)
            if i+1 < len(seq):
                expected_pairs[(term, seq[i+1])].add(doc_id)
        for term, positions in local.items():
            expected_terms[term][doc_id] = positions
    assert dict(expected_pairs) == idx['biword'], 'Biword postings mismatch'
    assert dict(expected_terms) == idx['positional'], 'Positional postings mismatch'
    stats = index_statistics(idx)
    assert stats['stored_positions'] == stats['phrase_token_count']
    return stats


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--dataset', default='dataset')
    parser.add_argument('--output', default='results/module05')
    args = parser.parse_args()
    root, output = Path(args.dataset).resolve(), Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    before = fingerprint(root)
    start = perf_counter()
    documents, errors = load_dataset(root)
    load_seconds = perf_counter()-start
    assert len(documents) == 65, f'Expected 65 documents; loaded {len(documents)}'
    assert not errors, errors
    print(f'Loaded {len(documents)} documents in {load_seconds:.3f}s', flush=True)
    construction = []
    # Each repetition rebuilds both indexes over freshly normalized text.
    for _ in range(5):
        idx = build_phrase_indexes(documents)
        construction.append({k: idx[k] for k in ('token_time', 'biword_time', 'positional_time')})
    stats = validate_indexes(idx)
    stats.update(extraction_errors=len(errors), extracted_words=sum(d['words'] for d in documents),
                 extraction_seconds=load_seconds, measurement_environment='Local Windows PC',
                 python_version=platform.python_version())
    save_csv(output/'index_statistics.csv', [stats])
    examples = [false_positive_evidence(idx, documents, e)
                for e in discover_false_positives(idx, count=3)]
    for example in examples:
        assert not example['direct_phrase_positions']
        assert example['doc_id'] not in positional_search(idx['positional'], example['query'].split())
    (output/'false_positive_examples.json').write_text(json.dumps(examples, indent=2), encoding='utf-8')
    rows, timings = run_phrase_experiments(idx, repetitions=30)
    for row in rows:
        tokens = json.loads(row['normalized_tokens'])
        assert positional_search(idx['positional'], tokens) == direct_search(idx['sequences'], tokens)
    for method in ('token_time', 'biword_time', 'positional_time'):
        samples = [c[method] for c in construction]
        timings.append(dict(phase='initialization' if method == 'token_time' else 'construction',
                            experiment='', method=method, repetitions=5,
                            median_seconds=statistics.median(samples), mean_seconds=statistics.mean(samples)))
    timings.append(dict(phase='initialization', experiment='', method='document_extraction',
                        repetitions=1, median_seconds=load_seconds, mean_seconds=load_seconds))
    save_csv(output/'phrase_experiments.csv', rows)
    save_csv(output/'benchmark_timings.csv', timings)
    assert fingerprint(root) == before, 'Dataset content changed'
    # Additional metadata stays in the report, leaving exactly six evidence files.
    report = ['# Module 5 — Local PC experimental report', '',
              'All timings are actual local Windows PC measurements, not BITS Virtual Lab measurements.', '',
              '## Implementation summary',
              'Biword dictionaries map adjacent token tuples to document-ID sets. Positional dictionaries map each term to document IDs and sorted zero-based token positions. Biword queries intersect pair postings; positional queries intersect offset-aligned positions. Single-term biword comparison explicitly uses the companion term dictionary.',
              'Normalization uses the existing NFKC tokenizer and lowercase, preserving stop words, numbers and hyphenated tokens; no stemming or lemmatization.', '',
              '## Dataset and index statistics',
              *[f'- {k}: {v}' for k,v in stats.items()],
              f'- File formats: {dict(Counter(d["format"] for d in documents))}',
              '- Full SHA-256 dataset fingerprints matched before and after execution.',
              '- Independently reconstructed every biword posting and every positional posting; all match.', '',
              '## Actual phrase experiments',
              '| ID | Query | Biword | Positional | Direct | Biword FP | Biword FN | Positional FP/FN | Biword P/R/F1 |',
              '|---|---|---:|---:|---:|---:|---:|---|---|']
    for r in rows:
        metrics = '/'.join('undefined' if r[f'biword_{k}'] is None else f'{r[f"biword_{k}"]:.4f}' for k in ('precision','recall','f1'))
        report.append(f'| {r["experiment"]} | {r["query"]} | {r["biword_count"]} | {r["positional_count"]} | {r["direct_count"]} | {r["biword_false_positives"]} | {r["biword_false_negatives"]} | {r["positional_false_positives"]}/{r["positional_false_negatives"]} | {metrics} |')
    report += ['', 'All returned positional document IDs AND occurrence start positions agree with independent direct token scanning for all ten queries. The CSV records full IDs, metrics and repeated timings.',
               'Precision is undefined for empty retrieved sets; recall is undefined for empty reference sets. F1 is 2TP/(retrieved+reference), undefined only when both sets are empty. Undefined values are blank in CSV. These are exact normalized-token phrase accuracy metrics, not semantic relevance assessments.', '',
               '## Biword false-positive analysis']
    for e in examples:
        report += [f'### {e["query"]}', f'Document {e["doc_id"]}: {e["filename"]}', e['explanation'],
                   f'Term positions: `{json.dumps(e["term_positions"])}`']
        for pair in e['biword_evidence']:
            report.append(f'- Biword {pair["biword"]}: positions {pair["positions"]}')
            for snippet in pair['snippets']:
                report.append(f'  - Extracted text near token {snippet["position"]}: {snippet["text"].replace(chr(10), " ")}')
    report += ['', '## Performance comparison',
               'Retrieval: 30 repetitions per query/method after one excluded warm-up. Construction/normalization: five complete builds. Extraction: one run. perf_counter timings exclude UI rendering; retrieval timings also exclude query normalization and index construction. Repeated builds may benefit from warm filesystem/CPU caches; no memory benchmark was requested.',
               '| Phase | Query | Method | Repetitions | Median ms | Mean ms |', '|---|---|---|---:|---:|---:|']
    for t in timings:
        report.append(f'| {t["phase"]} | {t["experiment"]} | {t["method"]} | {t["repetitions"]} | {t["median_seconds"]*1000:.6f} | {t["mean_seconds"]*1000:.6f} |')
    report += ['', '## Limitations',
               '- Executed on Python '+platform.python_version()+'. Python 3.12 grammar compatibility is checked separately; an actual Python 3.12 runtime is not installed/used.',
               '- Exactness means contiguous normalized extracted tokens. Punctuation, pages, paragraphs, table cells and worksheets are not structural phrase boundaries; separate documents never share positions.',
               '- Preserved hyphen glyphs and PDF extraction artifacts can affect matches. No OCR or extraction repair was introduced.',
               '- Automatic discovery is deterministic and bounded to 20,000 alphabetic three-token candidates; examples can be linguistically unnatural. It does not claim exhaustive corpus coverage.',
               '- No Module 4 relevance judgments were created. No virtual environment, notebook, later module, commit or push was created.', '',
               '## Conclusions and inferences',
               'Biword pair intersection is a candidate filter for longer phrases and can admit documents containing the pairs at separate locations. Positional offsets remove these false positives in the measured experiments. Two-token biword queries are exact under the same normalization. Performance and accuracy conclusions apply to this corpus and these measured queries.', '',
               '## Changed files',
               'Modified: app.py, phrase_retrieval.py, phrase_ui.py. Added: test_phrase_retrieval.py, test_phrase_app.py, run_module05.py, results/module05/*.',
               'Existing app.py changes and untracked evaluation modules predated this task and were preserved.', '',
               '## Test results and Streamlit verification',
               'See test_results.txt and the final verification addendum below.', '',
               '## Outstanding issues',
               'BITS Virtual Lab execution and Python 3.12 runtime validation remain outstanding. AppTest cannot simulate an operating-system file picker or actual browser CSV download; the export payload is checked separately.']
    (output/'module05_report.md').write_text('\n'.join(report)+'\n', encoding='utf-8')
    print(json.dumps(stats, indent=2), flush=True)
    print('False positives:', [(e['query'], e['doc_id']) for e in examples], flush=True)
    print('Corpus validation and evidence generation passed.', flush=True)


if __name__ == '__main__':
    main()
