"""Streamlit relevance assessment and evaluation interface."""
import hashlib
import json
import re
import os
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st
from evaluation import run_evaluation, validate_benchmark

QUERIES = [
    ('Q01', 'artificial neural networks', 'Documents explaining neural network concepts, architectures or applications.'),
    ('Q02', 'fuzzy logic applications', 'Documents explaining practical applications of fuzzy logic.'),
    ('Q03', 'induction motor', 'Documents substantially discussing induction motors.'),
    ('Q04', 'synchronous machines', 'Documents substantially discussing synchronous generators or motors.'),
    ('Q05', 'lithium ion batteries', 'Documents explaining lithium-ion battery technology or performance.'),
    ('Q06', 'DC DC converters', 'Documents explaining DC-to-DC conversion or converter design.'),
    ('Q07', 'power electronic converters', 'Documents substantially discussing power electronic conversion.'),
    ('Q08', 'grid-forming inverters', 'Documents explaining grid-forming inverter design, control or performance.'),
    ('Q09', 'microgrid control', 'Documents discussing control strategies for microgrids.'),
    ('Q10', 'voltage stability', 'Documents discussing power-system voltage stability.'),
    ('Q11', 'renewable energy generation', 'Documents discussing or reporting renewable electricity generation.'),
    ('Q12', 'electricity generation capacity', 'Documents reporting or discussing installed electricity generation capacity.'),
    ('Q13', 'optimal power flow', 'Documents explaining optimal power flow models or solutions.'),
    ('Q14', 'economic load dispatch', 'Documents explaining economic dispatch of generating units.'),
    ('Q15', '50 Hz frequency', 'Documents substantively discussing 50 Hz electrical frequency or operation.'),
]


def collection_signature(documents):
    h = hashlib.sha256()
    for d in sorted(documents, key=lambda d: d['doc_id']):
        h.update(json.dumps([d['doc_id'], d['filename'], d['text']], ensure_ascii=False).encode('utf-8'))
    return h.hexdigest()


SAVE_PATH = Path(__file__).resolve().parent / 'evaluation_queries.json'


def decode_judgments(payload, sig, ids):
    if not payload or payload['collection_signature'] != sig:
        raise ValueError('Saved judgments do not match this collection.')
    restored = {}
    for qid, entries in payload['judgments'].items():
        if qid not in {q[0] for q in QUERIES}:
            raise ValueError('Unknown benchmark query.')
        restored[qid] = {int(k): v for k, v in entries.items()}
        if any(k not in ids or v not in ('Relevant', 'Not relevant')
               for k, v in restored[qid].items()):
            raise ValueError('Invalid document judgment.')
    return restored


def save_judgments(sig, judgments):
    # Atomic replacement prevents partially written JSON on interruption.
    payload = {'collection_signature': sig, 'judgments': judgments}
    name = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8',
                dir=SAVE_PATH.parent, delete=False) as f:
            name = f.name
            json.dump(payload, f, indent=2)
        os.replace(name, SAVE_PATH)
    finally:
        if name and os.path.exists(name):
            os.unlink(name)


def render_evaluation(documents):
    st.header('Retrieval Quality Evaluation')
    st.caption('Independent binary relevance assessment followed by eight preprocessing experiments.')
    sig = collection_signature(documents)
    ids = {d['doc_id'] for d in documents}
    docmap = {d['doc_id']: d for d in documents}
    if not ids:
        st.info('Load documents first.')
        return
    if st.session_state.get('eval_signature') != sig:
        st.session_state.eval_signature = sig
        st.session_state.eval_judgments = {}
        st.session_state.eval_results = None
        if SAVE_PATH.exists():
            try:
                st.session_state.eval_judgments = decode_judgments(
                    json.loads(SAVE_PATH.read_text(encoding='utf-8')), sig, ids)
            except Exception as exc:
                st.warning(f'Local judgments not restored: {exc}')
    judgments = st.session_state.eval_judgments
    auto_save = st.checkbox('Automatically save judgments locally', value=True, key='eval_autosave')

    def persist():
        st.session_state.eval_results = None
        if auto_save:
            try:
                # Never silently overwrite judgments from another collection.
                if SAVE_PATH.exists():
                    old = json.loads(SAVE_PATH.read_text(encoding='utf-8'))
                    if old.get('collection_signature') != sig:
                        raise ValueError('Existing JSON belongs to a different collection. Back it up or rename it first; use Download relevance judgments meanwhile.')
                save_judgments(sig, st.session_state.eval_judgments)
                st.session_state.eval_save_message = 'Judgments saved locally.'
            except Exception as exc:
                st.session_state.eval_save_message = f'Auto-save failed: {exc}'

    message = st.session_state.pop('eval_save_message', '')
    if message:
        if message.startswith('Auto-save failed'):
            st.warning(message)
        else:
            st.success(message)
    with st.expander('Load saved relevance judgments'):
        upload = st.file_uploader('Judgment JSON', type=['json'], key='eval_upload')
        if st.button('Restore judgments', key='eval_restore'):
            try:
                restored = decode_judgments(json.loads(upload.getvalue()) if upload else None, sig, ids)
                st.session_state.eval_judgments = restored
                persist()
                st.rerun()
            except Exception as exc:
                st.error(str(exc))
    st.subheader('Relevance assessment')
    st.info('Judge substantive relevance to the information need. Search aids are not relevance labels. Review every document for each benchmark query.')
    qid = st.selectbox('Benchmark query', [q[0] for q in QUERIES], format_func=lambda x: next(f'{a}: {b}' for a,b,c in QUERIES if a == x), key='eval_qid')
    _, query, need = next(q for q in QUERIES if q[0] == qid)
    st.write('Information need:', need)
    current = judgments.setdefault(qid, {})
    st.progress(len(current)/len(ids), text=f'{len(current)} / {len(ids)} documents judged for {qid}')
    scope = st.radio('Assessment status', ['All', 'Unjudged', 'Relevant', 'Not relevant'], horizontal=True, key='eval_status')
    needle = st.text_input('Find documents by filename or extracted text (literal phrase)', key='eval_find').strip().casefold()
    visible = [i for i in sorted(ids) if (scope == 'All' or current.get(i, 'Unjudged') == scope) and (not needle or needle in docmap[i]['filename'].casefold() or needle in docmap[i]['text'].casefold())]
    st.caption(f'{len(visible)} of {len(ids)} documents shown. Filtering does not change judgments.')
    if visible:
        table = pd.DataFrame([{'Document ID': i, 'Filename': docmap[i]['filename'], 'Category': docmap[i].get('category', ''), 'Judgment': current.get(i, 'Unjudged')} for i in visible])
        st.dataframe(table, hide_index=True, width='stretch')
        navkey = f'eval_nav_{sig[:12]}_{qid}'
        if st.session_state.get(navkey) not in visible:
            st.session_state[navkey] = next((i for i in visible if i not in current), visible[0])
        def move(delta):
            pos = visible.index(st.session_state[navkey])
            st.session_state[navkey] = visible[max(0, min(len(visible)-1, pos+delta))]
        left, right = st.columns(2)
        left.button('Previous document', on_click=move, args=(-1,), disabled=st.session_state[navkey] == visible[0])
        right.button('Next document', on_click=move, args=(1,), disabled=st.session_state[navkey] == visible[-1])
        did = st.selectbox('Document to assess', visible, format_func=lambda i: f'{i:02d} - {docmap[i]["filename"]} [{current.get(i, "Unjudged")}]', key=navkey)
        text = docmap[did]['text']
        pattern_input = st.text_input('Context search (separate alternative terms with commas)', value=query.replace(' ', ', '), key=f'eval_context_{qid}')
        terms = [x.strip() for x in pattern_input.split(',') if x.strip()]
        if terms:
            pattern = re.compile('|'.join(re.escape(x) for x in sorted(set(terms), key=len, reverse=True)), re.IGNORECASE)
            matches = list(pattern.finditer(text))
            st.caption(f'{len(matches)} literal substring matches; not a relevance score.')
            if matches:
                for m in matches[:12]:
                    left_text = text[max(0,m.start()-100):m.start()]
                    right_text = text[m.end():m.end()+100]
                    # Plain text for safe rendering of arbitrary source content.
                    st.text(left_text + ' >>> ' + m.group() + ' <<< ' + right_text)
                if len(matches)>12:
                    st.caption('First 12 matches shown. Review the full text as needed.')
        with st.expander('Full document content', expanded=True):
            st.text_area('Document content for assessment', text, height=350, disabled=True, key=f'eval_content_{sig[:12]}_{did}')
        st.caption('Current judgment: ' + current.get(did, 'Unjudged'))
        cols = st.columns(3)
        for col, label in zip(cols, ['Relevant', 'Not relevant', 'Clear judgment']):
            if col.button(label, key=f'eval_mark_{label}'):
                if label == 'Clear judgment':
                    current.pop(did, None)
                else:
                    current[did] = label
                persist()
                st.rerun()
        with st.expander('Bulk assessment of reviewed documents'):
            st.caption('Select only documents you have already reviewed for this query. No automatic labels are assigned.')
            with st.form(f'eval_bulk_{sig[:12]}_{qid}_{scope}_{needle}'):
                chosen = st.multiselect('Reviewed documents', visible, format_func=lambda i: f'{i:02d} - {docmap[i]["filename"]}')
                label = st.radio('Apply judgment', ['Relevant', 'Not relevant', 'Clear judgment'], horizontal=True)
                confirmed = st.checkbox('I have reviewed the selected documents and confirm these judgments.')
                submit = st.form_submit_button('Apply bulk judgments')
            if submit:
                if not chosen or not confirmed:
                    st.warning('Select reviewed documents and confirm before applying.')
                else:
                    for i in chosen:
                        if label == 'Clear judgment':
                            current.pop(i, None)
                        else:
                            current[i] = label
                    persist()
                    st.rerun()
    else:
        st.info('No documents match the current filters. Change or clear the filters.')
    rows = []
    benchmark = []
    for key, text, _ in QUERIES:
        j = judgments.get(key, {})
        relevant = sorted(k for k,v in j.items() if v == 'Relevant')
        complete = set(j) == ids and bool(relevant)
        rows.append({'Query ID': key, 'Query': text, 'Judged': len(j), 'Relevant': len(relevant), 'Ready': complete})
        if complete:
            benchmark.append({'query_id': key, 'query': text, 'judged_ids': sorted(j), 'relevant_ids': relevant})
    st.dataframe(pd.DataFrame(rows), hide_index=True, width='stretch')
    payload = {'collection_signature': sig, 'judgments': judgments}
    st.download_button('Download relevance judgments', json.dumps(payload, indent=2), 'evaluation_queries.json', 'application/json')
    st.caption('Download a backup JSON after each session. Local auto-save is collection-specific. Commit verified judgments to GitHub when ready.')
    st.subheader('Automated evaluation')
    st.caption('Only fully judged queries with at least one relevant document are eligible. Start with a small benchmark and expand it; results apply only to selected queries.')
    ready = {q['query_id']: q for q in benchmark}
    if 'eval_selection' in st.session_state:
        st.session_state.eval_selection = [k for k in st.session_state.eval_selection if k in ready]
    selected = st.multiselect('Fully judged queries to evaluate', list(ready), default=list(ready), key='eval_selection')
    mode = st.radio('Evaluation retrieval mode', ['AND', 'OR'], horizontal=True, key='eval_mode')
    if st.button('Run All Eight Configurations', type='primary', disabled=not selected):
        st.session_state.eval_results = None
        try:
            bar = st.progress(0.0)
            chosen = [ready[k] for k in selected]
            validate_benchmark(documents, chosen)
            result = run_evaluation(documents, chosen, mode, progress=lambda i,n: bar.progress(i/n))
            st.session_state.eval_results = dict(result, selected=list(selected), mode=mode)
        except Exception as exc:
            st.error(f'Evaluation failed: {exc}')
    result = st.session_state.eval_results
    if result is not None:
        st.caption(f"Executed benchmark: {', '.join(result['selected'])} | Mode: {result['mode']}")
        if result['selected'] != list(selected) or result['mode'] != mode:
            st.warning('Displayed results are from the previous executed configuration.')
        summary = pd.DataFrame(result['summary'])
        details = pd.DataFrame(result['details'])
        st.subheader('Retrieval quality comparison')
        metrics = ['mean_precision','mean_recall','mean_f1','mean_precision_at_5','mean_precision_at_10','map']
        st.dataframe(summary[['configuration','method']+metrics], hide_index=True, width='stretch')
        st.bar_chart(summary, x='configuration', y=['mean_precision','mean_recall','mean_f1','map'])
        st.subheader('Stemming versus lemmatization')
        st.dataframe(summary[summary.configuration.isin(['E05','E06'])][['configuration','method']+metrics+['vocabulary','preprocessing_seconds']], hide_index=True, width='stretch')
        best = summary[summary.mean_f1 == summary.mean_f1.max()]
        st.write('Highest mean F1:', ', '.join(best.configuration), f'({best.mean_f1.iloc[0]:.4f})')
        st.caption('This comparison is conditional on the selected queries, binary judgments and retrieval mode. Timing is single-run and cache-dependent.')
        st.subheader('Performance and corpus statistics')
        st.dataframe(summary.drop(columns=metrics), hide_index=True, width='stretch')
        st.subheader('Query-level results')
        st.dataframe(details, hide_index=True, width='stretch')
        st.download_button('Download summary CSV', summary.to_csv(index=False), 'evaluation_summary.csv', 'text/csv')
        st.download_button('Download query results CSV', details.to_csv(index=False), 'evaluation_details.csv', 'text/csv')
