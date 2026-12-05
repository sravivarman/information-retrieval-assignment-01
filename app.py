import streamlit as st
import pandas as pd

from pathlib import Path
from time import perf_counter

from document_loader import (
    load_dataset,
    extract_text
)


st.set_page_config(
    page_title="Information Retrieval System",
    page_icon="🔍",
    layout="wide"
)


st.title("Information Retrieval System")

st.caption(
    "Information Retrieval | Assignment 01 | "
    "BITS Pilani WILP"
)


if "documents" not in st.session_state:
    st.session_state.documents = []

if "errors" not in st.session_state:
    st.session_state.errors = []

if "extraction_time" not in st.session_state:
    st.session_state.extraction_time = 0.0


# ----------------------------------------
# Dataset input
# ----------------------------------------

st.sidebar.header("Dataset Configuration")

source = st.sidebar.radio(
    "Document source",
    [
        "Existing Dataset",
        "Upload Documents"
    ]
)


if source == "Existing Dataset":

    st.sidebar.info(
        "Load documents from the dataset folder."
    )

    if st.sidebar.button("Load Dataset"):

        with st.spinner("Extracting documents..."):

            start = perf_counter()

            documents, errors = load_dataset()

            st.session_state.documents = documents
            st.session_state.errors = errors

            st.session_state.extraction_time = (
                perf_counter() - start
            )


else:

    uploaded_files = st.sidebar.file_uploader(
        "Upload documents",
        type=["pdf", "docx", "xlsx"],
        accept_multiple_files=True
    )

    if st.sidebar.button("Process Uploaded Documents"):

        documents = []
        errors = []

        start = perf_counter()

        with st.spinner("Processing uploaded documents..."):

            for file in uploaded_files or []:

                try:

                    text = extract_text(
                        file.name,
                        file.getvalue()
                    )

                    if not text:
                        raise ValueError(
                            "No extractable text"
                        )

                    documents.append({
                        "doc_id": len(documents) + 1,
                        "filename": file.name,
                        "path": file.name,
                        "category": "Uploaded Documents",
                        "format": Path(
                            file.name
                        ).suffix.lower(),
                        "size_bytes": file.size,
                        "text": text,
                        "characters": len(text),
                        "words": len(text.split())
                    })

                except Exception as error:

                    errors.append({
                        "filename": file.name,
                        "error": str(error)
                    })

        st.session_state.documents = documents
        st.session_state.errors = errors

        st.session_state.extraction_time = (
            perf_counter() - start
        )


if st.sidebar.button("Clear Dataset"):

    st.session_state.documents = []
    st.session_state.errors = []
    st.session_state.extraction_time = 0.0


documents = st.session_state.documents
errors = st.session_state.errors


# ----------------------------------------
# Dataset summary
# ----------------------------------------

st.header("Dataset Overview")

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Documents",
    len(documents)
)

c2.metric(
    "Extracted Words",
    f'{sum(d["words"] for d in documents):,}'
)

c3.metric(
    "Extraction Errors",
    len(errors)
)

c4.metric(
    "Extraction Time",
    f"{st.session_state.extraction_time:.2f} s"
)


if errors:

    with st.expander("Extraction Errors"):

        st.dataframe(
            pd.DataFrame(errors),
            hide_index=True
        )


if not documents:

    st.info(
        "Load the existing dataset or upload documents "
        "using the sidebar."
    )

    st.stop()


if len(documents) >= 50:

    st.success(
        "Minimum 50-document requirement satisfied."
    )

else:

    st.warning(
        "Fewer than 50 documents are currently loaded."
    )


# ----------------------------------------
# Document inventory
# ----------------------------------------

overview_tab, viewer_tab = st.tabs([
    "Document Inventory",
    "Document Viewer"
])


with overview_tab:

    inventory = pd.DataFrame([
        {
            "Document ID": d["doc_id"],
            "Filename": d["filename"],
            "Category": d["category"],
            "Format": d["format"],
            "Size (MB)": round(
                d["size_bytes"] / 1024**2, 3
            ),
            "Characters": d["characters"],
            "Words": d["words"]
        }
        for d in documents
    ])

    left, right = st.columns(2)

    with left:

        categories = st.multiselect(
            "Filter by category",
            sorted(inventory["Category"].unique())
        )

    with right:

        formats = st.multiselect(
            "Filter by format",
            sorted(inventory["Format"].unique())
        )

    filtered = inventory.copy()

    if categories:

        filtered = filtered[
            filtered["Category"].isin(categories)
        ]

    if formats:

        filtered = filtered[
            filtered["Format"].isin(formats)
        ]

    st.dataframe(
        filtered,
        hide_index=True,
        width="stretch"
    )

    st.subheader("Distribution by Format")

    st.bar_chart(
        inventory["Format"].value_counts()
    )

    st.subheader("Distribution by Category")

    st.bar_chart(
        inventory["Category"].value_counts()
    )


# ----------------------------------------
# Document viewer
# ----------------------------------------

with viewer_tab:

    document_map = {
        d["doc_id"]: d for d in documents
    }

    selected_id = st.selectbox(
        "Select a document",
        options=list(document_map),
        format_func=lambda doc_id: (
            f'{doc_id:02d} - '
            f'{document_map[doc_id]["filename"]}'
        )
    )

    selected = document_map[selected_id]

    st.subheader(selected["filename"])

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Characters",
        f'{selected["characters"]:,}'
    )

    c2.metric(
        "Words",
        f'{selected["words"]:,}'
    )

    c3.metric(
        "Format",
        selected["format"].upper()
    )

    st.write(
        "Category:",
        selected["category"]
    )

    st.text_area(
        "Extracted Document Text",
        value=selected["text"],
        height=400,
        disabled=True
    )
