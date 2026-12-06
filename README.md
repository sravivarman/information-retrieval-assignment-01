# Information Retrieval Application

A single Streamlit application for inspecting a mixed PDF, DOCX and XLSX collection, configuring text preprocessing, building indexes, and comparing retrieval methods.

## Run

Local execution was verified with Python 3.14.7. Python 3.12 grammar compatibility has been checked; target runtime validation is pending. Install dependencies from `requirements.txt`, then run:

```powershell
python -m pip install -r requirements.txt
python -m nltk.downloader stopwords wordnet omw-1.4
python -m streamlit run app.py
```

Run from the repository root so the existing dataset is found. The original dataset is read only; uploaded documents are processed in memory.

## Application workflow

- **Document Inventory / Document Viewer:** load the existing collection or upload supported files, inspect extraction errors, distributions and extracted text.
- **Text Preprocessing:** inspect Unicode normalization, tokenization, case, hyphen, stop-word, numeric and morphology options, with intermediate results and corpus statistics.
- **Inverted Index & Retrieval:** build term postings, inspect frequencies, and run AND/OR retrieval using the applied preprocessing configuration.
- **Retrieval Evaluation:** assess relevance and compare preprocessing configurations. Real relevance judgments must be supplied before semantic effectiveness can be evaluated; none are fabricated.
- **Phrase Retrieval:** build biword and positional indexes without a separate preprocessing run. Inspect postings, compare interactive queries against direct token scanning, and inspect retrieved text and false positives.
- **Dictionary Search:** compare an ordinary shuffled-insertion BST with a B-Tree built over the same inverted-index vocabulary and postings. Inspect bounded tree previews, lookup paths, Boolean rankings, repeated timing comparisons and B-Tree degree experiments.

Choose **Run All Phrase Experiments** to run the built-in query collection, discover real false positives, validate every posting, and compare exact matches, retrieval quality and performance. The interface displays full result tables, charts, positional evidence and extracted snippets. CSV downloads are generated on demand in memory. The application does not automatically write experiment files or reports.

Use the quick examples **artificial neural networks** and **renewable energy generation** to compare meaningful technical phrases and inspect their false-positive documents. Automatic false-positive discovery remains available for additional examples.

## Phrase retrieval behavior

Phrase normalization reuses the NFKC tokenizer and lowercase conversion, retaining stop words, numbers and hyphenated tokens. It applies no stemming or lemmatization. Biword postings map adjacent token pairs to document-ID sets; positional postings map each term to document IDs and sorted zero-based positions. Longer biword queries can return disconnected pair occurrences. Positional retrieval aligns consecutive offsets. Independent direct token scanning supplies exact-match ground truth, including occurrence positions. Single-term comparison uses the companion term dictionary because a biword dictionary cannot represent one-token documents.

Exactness applies to normalized extracted tokens. Punctuation, paragraphs, pages, cells and worksheets are not structural phrase boundaries, but matches never cross documents. Hyphen glyphs and extraction artifacts can affect matching. Indexes and dependent results are invalidated when the dataset changes, reloads or is cleared.

Precision is undefined for an empty retrieved set; recall is undefined for an empty reference set. F1 is undefined only when both sets are empty. Undefined values appear blank. Phrase metrics measure token-sequence accuracy, not semantic relevance.

Retrieval benchmarks use 30 repetitions after one excluded warm-up per query/method. Construction benchmarks use five fresh builds, measuring normalization and each index separately. Retrieval excludes extraction, query normalization, construction and rendering. These are local PC measurements; timer overhead, caches and desktop activity affect short timings. They are not Virtual Lab measurements. False-positive discovery is deterministic and bounded to 20,000 alphabetic three-token candidates; it is not exhaustive and can produce unusual phrases.

## Source organization

| File | Responsibility |
|---|---|
| `app.py` | Single application entry point, dataset controls and integrated tabs |
| `document_loader.py` | PDF, DOCX and XLSX extraction |
| `preprocessing.py` | Configurable normalization and preprocessing |
| `inverted_index.py` | Inverted index and Boolean retrieval |
| `evaluation.py`, `evaluation_ui.py` | Relevance metrics and evaluation interface |
| `phrase_retrieval.py` | Phrase algorithms, consistency checks, discovery and reusable in-memory experiments |
| `phrase_ui.py` | Phrase inspection, comparisons, benchmarks, charts and CSV downloads |
| `dictionary_search.py`, `dictionary_ui.py` | BST/B-Tree structures, validation, comparable retrieval benchmarks and integrated interface |
| `test_evaluation.py` | Controlled relevance-metric regression tests |
| `test_phrase_retrieval.py` | Controlled phrase algorithm and analysis tests |
| `test_phrase_app.py` | Streamlit workflow integration test using the actual collection |
| `test_dictionary_search.py`, `test_dictionary_app.py` | Tree invariants, retrieval equivalence and integrated tab checks |

## Validation

```powershell
python -m unittest discover -v
```

The integration test expects the supplied 65-document collection. Set `IR_DATASET_PATH` to its location if running the test from a separate source checkout. It checks loading, tabs, construction, queries, discovery, experiments, CSV controls and dataset invalidation. AppTest cannot verify an operating-system file picker or actual browser download delivery; verify those manually. Algorithm tests use controlled documents and an independent sequence oracle.

Python 3.12 grammar checks do not replace executing tests on a Python 3.12 runtime and in the target Virtual Lab environment. This README describes application operation; the final assignment report is deferred until all assignment requirements are complete.

## Tolerant Retrieval

Load documents and open **Tolerant Retrieval**. Choose a gram length and build the index. The tab uses the applied preprocessing settings, or the dictionary search baseline when no settings have been applied.

Try `comput*`, `*verter`, `trans*ion`, or `wom?n`. Wildcard clauses use Unicode normalization and the active case setting, then match whole indexed terms. Use the indexed form for stemmed, lemmatized, or split words. Plain clauses use the full preprocessing pipeline. Each wildcard clause unions its term postings before clauses are combined with AND or OR. Rankings use matched clause count, total term frequency, and document ID.

Enter a single term for spelling correction, choose an edit-distance limit, and explicitly select a suggestion to retrieve its documents. A safe length fallback covers short terms and other queries for which an edit could destroy every shared gram.

**Run Tolerant Retrieval Experiments** runs ten wildcard and ten spelling workloads, checks their results against exhaustive vocabulary scans, and displays timings in nanoseconds. Each reported query timing is the median of three runs. Exhaustive validation, rendering and CSV generation are excluded. Downloads are generated in memory.

## Pooled evaluation

Load the supplied collection and open **Retrieval Evaluation → Pooled Evaluation**.
Select **Generate relevance pools** to freeze the ten-query AND experiment across E01–E08.
The pool combines each configuration's top ten results. Pool provenance is available
separately from the assessment view. Review each query's information need and pooled
documents, then mark each document relevant or not relevant.

Use **Save pooled progress** or download the assessment JSON before leaving. Restore
from the local save or upload a backup. The separate versioned save supports incomplete
assessments. The existing full-collection judgment file is independent.

After completing the pool judgments, run the effectiveness comparison. Precision uses
fixed cutoffs. Recall, F1 and AP are pool-relative at rank ten and are undefined when
the pool contains no relevant document. Precision and reciprocal rank are zero for
those pools. Construction and search timings exclude assessment and rendering.

### Load or upload a collection

From the sidebar, choose **Existing Dataset → Load Dataset** for the supplied
65 documents, or choose **Upload Documents**, select PDF, DOCX, or XLSX files,
then click **Process Uploaded Documents**. A processed upload replaces the
active collection. **Document Viewer** shows each document's metadata and
extracted text. Files without extractable text and extraction failures appear
under extraction errors. If separate uploaded files share a filename, each
successful extraction gets its own document ID. **Clear Dataset** clears the
active collection and its derived retrieval state.

### Reproduce the approved pooled benchmark

The Git-ignored `pooled_evaluation.json` contains approved judgments and frozen
rankings. A fresh clone needs a private copy. From the approved session, use
**Download pooled assessment JSON** and keep a backup outside the repository.
The exported JSON can differ in formatting while preserving the same data.
Transfer it privately to an authorized environment.

1. Load the original 65-document collection.
2. Go to **Retrieval Evaluation → Pooled Evaluation**, select the JSON in
   **Pooled assessment JSON**, and click **Restore pooled assessment**. The
   application checks collection identity, protocol, rankings and labels.
3. Confirm **119/119** assessed pairs, with 63 Relevant and 56 Not relevant.
   The approved experiment uses ten queries, E01–E08, AND retrieval, pool depth 10,
   and evaluation cutoff 10.
4. Enable **Show pooled effectiveness evaluation** and compare the resulting
   tables and CSVs with the frozen benchmark. Pool-relative recall and MAP use
   judged relevant documents in the pool, while full-collection evaluation
   requires judgments across the entire loaded collection.

The approved benchmark contains eight independently human-assessed judgments
and 111 AI-assisted, user-approved judgments. For a different collection or
protocol, use a separate experiment and compatible assessment.

Actual Python 3.12 runtime validation and authenticated external Streamlit
access in the BITS Virtual Lab are pending. Transfer the approved assessment
privately for that verification.
