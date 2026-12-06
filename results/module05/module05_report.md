# Module 5 — Local PC experimental report

All timings are actual local Windows PC measurements, not BITS Virtual Lab measurements.

## Implementation summary
Biword dictionaries map adjacent token tuples to document-ID sets. Positional dictionaries map each term to document IDs and sorted zero-based token positions. Biword queries intersect pair postings; positional queries intersect offset-aligned positions. Single-term biword comparison explicitly uses the companion term dictionary.
Normalization uses the existing NFKC tokenizer and lowercase, preserving stop words, numbers and hyphenated tokens; no stemming or lemmatization.

## Dataset and index statistics
- document_count: 65
- phrase_token_count: 818000
- biword_vocabulary: 375011
- biword_postings: 480443
- biword_occurrences: 817935
- positional_vocabulary: 115525
- positional_postings: 182718
- stored_positions: 818000
- tokenization_seconds: 0.2945823000045493
- biword_construction_seconds: 0.5372735999990255
- positional_construction_seconds: 0.7957433999981731
- extraction_errors: 0
- extracted_words: 679259
- extraction_seconds: 45.58249369999976
- measurement_environment: Local Windows PC
- python_version: 3.14.7
- File formats: {'.docx': 29, '.pdf': 23, '.xlsx': 13}
- Full SHA-256 dataset fingerprints matched before and after execution.
- Independently reconstructed every biword posting and every positional posting; all match.

## Actual phrase experiments
| ID | Query | Biword | Positional | Direct | Biword FP | Biword FN | Positional FP/FN | Biword P/R/F1 |
|---|---|---:|---:|---:|---:|---:|---|---|
| P01 | power electronic converters | 5 | 5 | 5 | 0 | 0 | 0/0 | 1.0000/1.0000/1.0000 |
| P02 | artificial neural networks | 5 | 4 | 4 | 1 | 0 | 0/0 | 0.8000/1.0000/0.8889 |
| P03 | lithium ion batteries | 0 | 0 | 0 | 0 | 0 | 0/0 | undefined/undefined/undefined |
| P04 | grid-forming inverter | 6 | 6 | 6 | 0 | 0 | 0/0 | 1.0000/1.0000/1.0000 |
| P05 | renewable energy generation | 7 | 6 | 6 | 1 | 0 | 0/0 | 0.8571/1.0000/0.9231 |
| P06 | power system | 23 | 23 | 23 | 0 | 0 | 0/0 | 1.0000/1.0000/1.0000 |
| P07 | of the | 61 | 61 | 61 | 0 | 0 | 0/0 | 1.0000/1.0000/1.0000 |
| P08 | 50 Hz | 11 | 11 | 11 | 0 | 0 | 0/0 | 1.0000/1.0000/1.0000 |
| P09 | xyznonexistent phrase | 0 | 0 | 0 | 0 | 0 | 0/0 | undefined/undefined/undefined |
| P10 | advisor a bomb | 1 | 0 | 0 | 1 | 0 | 0/0 | 0.0000/undefined/0.0000 |

All returned positional document IDs AND occurrence start positions agree with independent direct token scanning for all ten queries. The CSV records full IDs, metrics and repeated timings.
Precision is undefined for empty retrieved sets; recall is undefined for empty reference sets. F1 is 2TP/(retrieved+reference), undefined only when both sets are empty. Undefined values are blank in CSV. These are exact normalized-token phrase accuracy metrics, not semantic relevance assessments.

## Biword false-positive analysis
### advisor a bomb
Document 1: AIAES_Section_01_AI_and_Machine_Learning.docx
Each adjacent query pair occurs, but their start positions do not form the full contiguous sequence. Pair-set intersection admits this document; offset-aligned positional intersection rejects it.
Term positions: `{"advisor": [3270], "a": [22, 209, 216, 329, 467, 483, 489, 551, 626, 639, 666, 676, 690, 768, 822, 826, 915, 929, 932, 942, 964, 1008, 1017, 1042, 1080, 1120, 1123, 1126, 1131, 1152, 1243, 1341, 1371, 1431, 1480, 1496, 1502, 1555, 1561, 1565, 1569, 1573, 1579, 1605, 1635, 1659, 1682, 1749, 1769, 1872, 1888, 1923, 2008, 2012, 2073, 2084, 2087, 2180, 2209, 2248, 2251, 2258, 2263, 2303, 2309, 2324, 2336, 2341, 2353, 2381, 2397, 2419, 2426, 2445, 2448, 2469, 2475, 2499, 2683, 2727, 2780, 2801, 2987, 3258, 3267, 3271, 3294, 3301, 3313, 3420, 3444, 3468, 3500, 3504, 3512, 3539, 3558, 3565, 3587, 3596, 3608, 3627, 3630, 3640, 3658, 3715, 3735, 3751, 3759, 3770, 3778, 3781, 3790, 3843, 3850, 3887, 3901, 3917, 3935, 3987, 3992, 4087, 4090, 4123], "bomb": [552]}`
- Biword ['advisor', 'a']: positions [3270]
  - Extracted text near token 3270: le Classes of Users can be,  A non-expert client seeking direct advice (ES acts as a Consultant or Advisor) A student who wants to learn (ES acts as an Instructor)  An ES builder improving or increasing the k
- Biword ['a', 'bomb']: positions [551]
  - Extracted text near token 551: eveloping an AI Robot which in turn can do the risky things for us. Let it be going to mars, defuse a bomb, explore the deepest parts of oceans, mining for coal and oil, it can be used effectively in any ki
### advisor a bond
Document 1: AIAES_Section_01_AI_and_Machine_Learning.docx
Each adjacent query pair occurs, but their start positions do not form the full contiguous sequence. Pair-set intersection admits this document; offset-aligned positional intersection rejects it.
Term positions: `{"advisor": [3270], "a": [22, 209, 216, 329, 467, 483, 489, 551, 626, 639, 666, 676, 690, 768, 822, 826, 915, 929, 932, 942, 964, 1008, 1017, 1042, 1080, 1120, 1123, 1126, 1131, 1152, 1243, 1341, 1371, 1431, 1480, 1496, 1502, 1555, 1561, 1565, 1569, 1573, 1579, 1605, 1635, 1659, 1682, 1749, 1769, 1872, 1888, 1923, 2008, 2012, 2073, 2084, 2087, 2180, 2209, 2248, 2251, 2258, 2263, 2303, 2309, 2324, 2336, 2341, 2353, 2381, 2397, 2419, 2426, 2445, 2448, 2469, 2475, 2499, 2683, 2727, 2780, 2801, 2987, 3258, 3267, 3271, 3294, 3301, 3313, 3420, 3444, 3468, 3500, 3504, 3512, 3539, 3558, 3565, 3587, 3596, 3608, 3627, 3630, 3640, 3658, 3715, 3735, 3751, 3759, 3770, 3778, 3781, 3790, 3843, 3850, 3887, 3901, 3917, 3935, 3987, 3992, 4087, 4090, 4123], "bond": [1432]}`
- Biword ['advisor', 'a']: positions [3270]
  - Extracted text near token 3270: le Classes of Users can be,  A non-expert client seeking direct advice (ES acts as a Consultant or Advisor) A student who wants to learn (ES acts as an Instructor)  An ES builder improving or increasing the k
- Biword ['a', 'bond']: positions [1431]
  - Extracted text near token 1431: ficiently but they cannot replace the human connection that makes the team. Machines cannot develop a bond with humans which is an essential attribute when comes to Team Management.  5) Lacking Out of Box T
### advisor a box
Document 1: AIAES_Section_01_AI_and_Machine_Learning.docx
Each adjacent query pair occurs, but their start positions do not form the full contiguous sequence. Pair-set intersection admits this document; offset-aligned positional intersection rejects it.
Term positions: `{"advisor": [3270], "a": [22, 209, 216, 329, 467, 483, 489, 551, 626, 639, 666, 676, 690, 768, 822, 826, 915, 929, 932, 942, 964, 1008, 1017, 1042, 1080, 1120, 1123, 1126, 1131, 1152, 1243, 1341, 1371, 1431, 1480, 1496, 1502, 1555, 1561, 1565, 1569, 1573, 1579, 1605, 1635, 1659, 1682, 1749, 1769, 1872, 1888, 1923, 2008, 2012, 2073, 2084, 2087, 2180, 2209, 2248, 2251, 2258, 2263, 2303, 2309, 2324, 2336, 2341, 2353, 2381, 2397, 2419, 2426, 2445, 2448, 2469, 2475, 2499, 2683, 2727, 2780, 2801, 2987, 3258, 3267, 3271, 3294, 3301, 3313, 3420, 3444, 3468, 3500, 3504, 3512, 3539, 3558, 3565, 3587, 3596, 3608, 3627, 3630, 3640, 3658, 3715, 3735, 3751, 3759, 3770, 3778, 3781, 3790, 3843, 3850, 3887, 3901, 3917, 3935, 3987, 3992, 4087, 4090, 4123], "box": [1449, 1562]}`
- Biword ['advisor', 'a']: positions [3270]
  - Extracted text near token 3270: le Classes of Users can be,  A non-expert client seeking direct advice (ES acts as a Consultant or Advisor) A student who wants to learn (ES acts as an Instructor)  An ES builder improving or increasing the k
- Biword ['a', 'box']: positions [1561]
  - Extracted text near token 1561:  past), or can themselves write other algorithms.  An algorithm is a kind of container. It provides a box for storing a method to solve a particular kind of a problem. Algorithms process data through a ser

## Performance comparison
Retrieval: 30 repetitions per query/method after one excluded warm-up. Construction/normalization: five complete builds. Extraction: one run. perf_counter timings exclude UI rendering; retrieval timings also exclude query normalization and index construction. Repeated builds may benefit from warm filesystem/CPU caches; no memory benchmark was requested.
| Phase | Query | Method | Repetitions | Median ms | Mean ms |
|---|---|---|---:|---:|---:|
| retrieval | P01 | biword | 30 | 0.001000 | 0.001093 |
| retrieval | P01 | positional | 30 | 0.100900 | 0.251767 |
| retrieval | P01 | direct | 30 | 45.707650 | 46.282997 |
| retrieval | P02 | biword | 30 | 0.001000 | 0.003187 |
| retrieval | P02 | positional | 30 | 0.021000 | 0.025130 |
| retrieval | P02 | direct | 30 | 43.657100 | 45.643477 |
| retrieval | P03 | biword | 30 | 0.000800 | 0.000863 |
| retrieval | P03 | positional | 30 | 0.013600 | 0.013930 |
| retrieval | P03 | direct | 30 | 45.010600 | 47.759613 |
| retrieval | P04 | biword | 30 | 0.000800 | 0.000867 |
| retrieval | P04 | positional | 30 | 0.031000 | 0.031563 |
| retrieval | P04 | direct | 30 | 44.474100 | 44.951197 |
| retrieval | P05 | biword | 30 | 0.001100 | 0.001110 |
| retrieval | P05 | positional | 30 | 0.254900 | 0.264303 |
| retrieval | P05 | direct | 30 | 44.431450 | 46.072170 |
| retrieval | P06 | biword | 30 | 0.001000 | 0.001040 |
| retrieval | P06 | positional | 30 | 0.319700 | 0.361470 |
| retrieval | P06 | direct | 30 | 45.434450 | 46.378393 |
| retrieval | P07 | biword | 30 | 0.001550 | 0.001550 |
| retrieval | P07 | positional | 30 | 3.141450 | 3.629447 |
| retrieval | P07 | direct | 30 | 46.947700 | 48.155597 |
| retrieval | P08 | biword | 30 | 0.001500 | 0.002507 |
| retrieval | P08 | positional | 30 | 0.041700 | 0.061617 |
| retrieval | P08 | direct | 30 | 45.628850 | 46.121063 |
| retrieval | P09 | biword | 30 | 0.000850 | 0.001177 |
| retrieval | P09 | positional | 30 | 0.001000 | 0.001057 |
| retrieval | P09 | direct | 30 | 43.886000 | 45.271603 |
| retrieval | P10 | biword | 30 | 0.001000 | 0.001067 |
| retrieval | P10 | positional | 30 | 0.007800 | 0.007850 |
| retrieval | P10 | direct | 30 | 44.738450 | 47.005520 |
| initialization |  | token_time | 5 | 282.735600 | 290.797100 |
| construction |  | biword_time | 5 | 636.610700 | 615.150420 |
| construction |  | positional_time | 5 | 658.450600 | 689.719380 |
| initialization |  | document_extraction | 1 | 45582.493700 | 45582.493700 |

## Limitations
- Executed on Python 3.14.7. Python 3.12 grammar compatibility is checked separately; an actual Python 3.12 runtime is not installed/used.
- Exactness means contiguous normalized extracted tokens. Punctuation, pages, paragraphs, table cells and worksheets are not structural phrase boundaries; separate documents never share positions.
- Preserved hyphen glyphs and PDF extraction artifacts can affect matches. No OCR or extraction repair was introduced.
- Automatic discovery is deterministic and bounded to 20,000 alphabetic three-token candidates; examples can be linguistically unnatural. It does not claim exhaustive corpus coverage.
- No Module 4 relevance judgments were created. No virtual environment, notebook, later module, commit or push was created.

## Conclusions and inferences
Biword pair intersection is a candidate filter for longer phrases and can admit documents containing the pairs at separate locations. Positional offsets remove these false positives in the measured experiments. Two-token biword queries are exact under the same normalization. Performance and accuracy conclusions apply to this corpus and these measured queries.

## Changed files
Modified: app.py, phrase_retrieval.py, phrase_ui.py. Added: test_phrase_retrieval.py, test_phrase_app.py, run_module05.py, results/module05/*.
Existing app.py changes and untracked evaluation modules predated this task and were preserved.

## Test results and Streamlit verification
See test_results.txt and the final verification addendum below.

## Outstanding issues
BITS Virtual Lab execution and Python 3.12 runtime validation remain outstanding. AppTest cannot simulate an operating-system file picker or actual browser CSV download; the export payload is checked separately.

## Final verification addendum

PASS WITH LIMITATIONS: 27 tests passed (18 phrase algorithm tests, 8 unchanged evaluation regression tests, and 1 full-corpus Streamlit AppTest workflow). All 12 project Python files passed syntax compilation and Python 3.12 grammar parsing. Python 3.12 runtime execution remains unverified.

AppTest verified startup, real loading of 65 documents, all six tabs, construction, displayed statistics, searches, single/empty/unknown queries, discovery, false-positive display, ten batch experiments, CSV export control/payload, content-change invalidation with stable IDs, real reload, clear, and empty upload processing. File-picker interaction and browser download delivery require manual browser verification.

Windows access restrictions required approved access for Git and repository writes. No global Git configuration was changed. The existing Python launcher emits a location warning but executed Python 3.14.7 successfully. AppTest bare-mode context warnings are expected. Timings reflect an active desktop, without CPU affinity or process isolation; initial exploratory checks overlapped, while final corpus benchmarks and AppTest ran sequentially.

Only the six intended source/test files changed relative to the task baseline: app.py, phrase_retrieval.py, phrase_ui.py, run_module05.py, test_phrase_app.py, test_phrase_retrieval.py. All other top-level files retained their SHA-256 hashes. Dataset SHA-256 hashes matched the initial audit and the corpus runner’s before/after check.

### Git status

```text
 M app.py
?? evaluation.py
?? evaluation_queries.json
?? evaluation_ui.py
?? phrase_retrieval.py
?? phrase_ui.py
?? results/
?? run_module05.py
?? test_evaluation.py
?? test_phrase_app.py
?? test_phrase_retrieval.py
```

### Git diff statistics

```text
 app.py | 19 +++++++++++++++++--
 1 file changed, 17 insertions(+), 2 deletions(-)
```

### Git diff whitespace check

```text
(clean)
```

Reviewed the full tracked Git diff and the baseline-to-final diffs of the pre-existing untracked phrase modules. The only additional app.py changes made by this task are the reset import and reset calls on dataset load, upload processing and clear. Existing evaluation code and evaluation_queries.json were preserved.

Recommended commit message: `Complete Module 5 phrase retrieval validation and corpus evidence`
