import json
from pathlib import Path

from app.rag.evaluator import compute_citation_precision, compute_recall_and_mrr
from app.rag.reranker import rerank_chunks
from app.rag.retriever import RetrievedChunk

GOLDEN_PATH = Path(__file__).resolve().parents[1] / "eval" / "golden_dataset.json"


def test_golden_dataset_loads_valid_cases() -> None:
    cases = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
    assert len(cases) >= 5
    assert any(c["expected_schemes"] == [] for c in cases)


def test_eval_recall_and_mrr_on_reranked_candidates() -> None:
    candidates = [
        RetrievedChunk(
            chunk_id="c1",
            document_id="d1",
            scheme_id="s1",
            scheme_title="General Administrative Circular",
            page_number=1,
            section_title="Intro",
            text="Office timings and district nodal officer contact details.",
            score=0.80,
        ),
        RetrievedChunk(
            chunk_id="c2",
            document_id="d2",
            scheme_id="s2",
            scheme_title="PM-KISAN Samman Nidhi",
            page_number=2,
            section_title="Benefits",
            text="Small and marginal farmers receive Rs 6000 annual financial benefit under PM-KISAN.",
            score=0.79,
        ),
    ]
    ranked = rerank_chunks(
        "What is the annual financial benefit under PM-KISAN for small farmers?",
        candidates,
        top_k=2,
    )
    recall, mrr = compute_recall_and_mrr(
        [c.scheme_title for c in ranked],
        ["PM-KISAN"],
        k=2,
    )
    assert recall == 1.0
    assert mrr == 1.0


def test_citation_precision_catches_fabricated_indices() -> None:
    assert compute_citation_precision("PM-KISAN gives ₹6,000/year [1].", 2) == 1.0
    assert compute_citation_precision("Benefit [1] and fake [9].", 2) == 0.5
    assert compute_citation_precision("No official guidelines found.", 0) == 1.0
