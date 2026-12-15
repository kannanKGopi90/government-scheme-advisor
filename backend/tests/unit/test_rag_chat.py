import uuid

from app.database.models import UserProfileModel
from app.rag.chain import extract_valid_citation_indices, format_context_blocks
from app.rag.reranker import rerank_chunks
from app.rag.retriever import RetrievedChunk, build_profile_filter


def test_build_profile_filter_includes_state_and_income() -> None:
    profile = UserProfileModel(
        user_id=uuid.uuid4(),
        name="Asha",
        state="Maharashtra",
        annual_income=180000,
    )
    qdrant_filter = build_profile_filter(profile)
    assert qdrant_filter.must is not None
    assert len(qdrant_filter.must) == 3


def test_rerank_chunks_prioritizes_lexical_overlap() -> None:
    c1 = RetrievedChunk(
        chunk_id="1",
        document_id="d1",
        scheme_id="s1",
        scheme_title="PM-KISAN",
        page_number=2,
        section_title="Benefits",
        text="General administrative procedures for district offices.",
        score=0.75,
    )
    c2 = RetrievedChunk(
        chunk_id="2",
        document_id="d1",
        scheme_id="s1",
        scheme_title="PM-KISAN",
        page_number=3,
        section_title="Eligibility",
        text="Small and marginal farmers receive 6000 INR per year under PM-KISAN.",
        score=0.74,
    )
    ranked = rerank_chunks("PM-KISAN farmers 6000 INR", [c1, c2], top_k=1)
    assert len(ranked) == 1
    assert ranked[0].chunk_id == "2"


def test_extract_valid_citation_indices_filters_out_of_range() -> None:
    text = "You qualify for PM-KISAN [2] and PMAY [1]. Ignore [99] and duplicate [2]."
    assert extract_valid_citation_indices(text, max_index=3) == [2, 1]


def test_format_context_blocks_includes_page_and_section() -> None:
    chunk = RetrievedChunk(
        chunk_id="1",
        document_id="d1",
        scheme_id="s1",
        scheme_title="PM-KISAN",
        page_number=4,
        section_title="Documents Required",
        text="Aadhaar card and land record.",
        score=0.9,
    )
    formatted = format_context_blocks([chunk])
    assert "[1] Scheme: PM-KISAN (Page 4 | Section: Documents Required)" in formatted
