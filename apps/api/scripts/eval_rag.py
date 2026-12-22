"""Reproducible RAG evaluation comparing keyword vs semantic retrieval (08D).

Uses a synthetic 30-chunk corpus (6 subjects) and 20 labeled queries.
Writes machine-readable results to apps/api/evaluations/rag_eval_08d/report.json.
"""
import hashlib
import json
import tempfile
import time
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.models.schema import Document, DocumentChunk, User
from app.services.document_service import (
    index_document_embeddings,
    retrieve_chunks,
    retrieve_semantic_chunks,
)
from app.services.embedding_service import get_embedder

CORPUS = [
    # Computer Science (1-5)
    "A central processing unit fetches, decodes, and executes instructions stored in memory.",
    "Hash tables provide average constant-time key-value lookup using a hash function.",
    "Binary search locates an element in a sorted array in logarithmic time.",
    "Deadlock occurs when processes wait cyclically for resources held by each other.",
    "Garbage collection automatically reclaims heap memory that is no longer reachable.",
    # Cybersecurity (6-10)
    "Multi-factor authentication protects user accounts by requiring a second verification factor.",
    "Cross-site request forgery tricks an authenticated browser into submitting unintended requests.",
    "Argon2id is a memory-hard password hashing algorithm resistant to GPU brute-force attacks.",
    "TLS encrypts network traffic in transit to prevent eavesdropping and tampering.",
    "Least privilege restricts every user and service to only the permissions it requires.",
    # Mathematics (11-15)
    "A prime number is an integer greater than one divisible only by one and itself.",
    "The Pythagorean theorem relates the sides of a right triangle as a squared plus b squared equals c squared.",
    "A derivative measures the instantaneous rate of change of a function with respect to its input.",
    "Matrix multiplication is associative but not generally commutative.",
    "Bayes theorem updates the probability of a hypothesis given new observed evidence.",
    # Biology (16-20)
    "Photosynthesis converts sunlight, water, and carbon dioxide into glucose and oxygen in plants.",
    "Mitochondria generate most of a eukaryotic cell's supply of adenosine triphosphate.",
    "DNA carries genetic instructions arranged in a double helix of complementary base pairs.",
    "Healthy garden plants need nutrient-rich soil, regular watering, and adequate sunlight.",
    "Vaccines train the immune system to recognize pathogens without causing severe disease.",
    # Business (21-25)
    "Gross margin is revenue minus cost of goods sold divided by total revenue.",
    "Customer churn measures the percentage of subscribers who cancel during a given period.",
    "Cash flow tracks actual money entering and leaving a business over time.",
    "A refund policy defines the time window during which customers may return purchases.",
    "Product-market fit indicates strong sustained demand from a target customer segment.",
    # General Knowledge (26-30)
    "The moon orbits the Earth approximately once every twenty-seven days.",
    "Water boils at one hundred degrees Celsius at standard atmospheric pressure.",
    "The Pacific Ocean is the largest and deepest oceanic basin on Earth.",
    "Mount Everest is the highest mountain above sea level in the Himalayas.",
    "Solar eclipses happen when the moon passes between the Earth and the sun.",
]

# (query, expected_chunk_index or None for unrelated)
QUERIES = [
    ("How does a processor handle instructions?", 1),
    ("Average O(1) dictionary lookup data structure", 2),
    ("Finding an item quickly in an ordered list", 3),
    ("Two threads blocked waiting on each other forever", 4),
    ("Automatic memory reclamation for unused objects", 5),
    ("How do I stop unauthorized people from entering my account?", 6),
    ("Preventing forged state-changing browser requests", 7),
    ("Recommended memory-hard algorithm for storing passwords", 8),
    ("Encrypting data traveling over the internet", 9),
    ("Giving users only the minimum required access", 10),
    ("Integer divisible solely by itself and one", 11),
    ("Formula for the hypotenuse of a right triangle", 12),
    ("Instantaneous slope of a curve", 13),
    ("Is multiplying matrices order-independent?", 14),
    ("Updating belief probability after seeing evidence", 15),
    ("How do plants make sugar from sunlight?", 16),
    ("Powerhouse organelle producing ATP energy", 17),
    ("Double helix molecule storing heredity", 18),
    ("What helps vegetation grow properly?", 19),
    ("How do I bake sourdough bread at home?", None),  # unrelated
]


def _score_run(hits_list: list[tuple[int | None, list[dict]]], k: int = 3) -> dict:
    labeled = [(exp, h) for exp, h in hits_list if exp is not None]
    unrel = [h for exp, h in hits_list if exp is None]

    hit_at_k = 0
    rr_sum = 0.0
    prec_sum = 0.0
    for exp, hits in labeled:
        top = [r["chunk_index"] for r in hits[:k]]
        if exp in top:
            hit_at_k += 1
            rank = top.index(exp) + 1
            rr_sum += 1.0 / rank
            prec_sum += 1.0 / k
    n = len(labeled)
    no_res_ok = sum(1 for h in unrel if len(h) == 0)
    return {
        "labeled_queries": n,
        "unrelated_queries": len(unrel),
        f"hit_rate@{k}": round(hit_at_k / n, 4),
        f"recall@{k}": round(hit_at_k / n, 4),
        f"precision@{k}": round(prec_sum / n, 4),
        f"mrr@{k}": round(rr_sum / n, 4),
        "unrelated_no_result_accuracy": round(no_res_ok / max(1, len(unrel)), 4),
    }


def main() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="nova_eval08d_"))
    eng = create_engine("sqlite:///" + (tmp / "eval.db").as_posix(), connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=eng)
    Session = sessionmaker(bind=eng)
    db = Session()

    u = User(full_name="Eval User", email="eval08d@nova.dev", password_hash="x")
    db.add(u)
    db.flush()
    uid = u.id
    d = Document(user_id=uid, object_key=uid + "/eval.txt", filename="eval_corpus.txt", detected_format="txt", size_bytes=len("\n".join(CORPUS)), status="ready")
    db.add(d)
    db.flush()

    chunks = [DocumentChunk(document_id=d.id, chunk_index=i + 1, page_number=(i // 5) + 1, text=t) for i, t in enumerate(CORPUS)]
    db.add_all(chunks)
    db.flush()

    t_load0 = time.monotonic()
    emb = get_embedder()
    emb.embed_texts(["warmup"])
    load_s = round(time.monotonic() - t_load0, 3)

    t_idx0 = time.monotonic()
    index_document_embeddings(db, d, chunks, emb)
    db.commit()
    idx_s = round(time.monotonic() - t_idx0, 3)

    # Embed all queries once for threshold analysis
    q_vecs = []
    t_q0 = time.monotonic()
    for qtext, _ in QUERIES:
        q_vecs.append(emb.embed_texts([qtext])[0])
    q_embed_ms = round((time.monotonic() - t_q0) * 1000 / len(QUERIES), 2)

    kw_runs = [(exp, retrieve_chunks(db, uid, None, "library", q, top_k=3)) for q, exp in QUERIES]
    sem_default = [
        (exp, retrieve_semantic_chunks(db, uid, None, "library", qv, top_k=3, min_score=0.25, expected_model_name=emb.model_name))
        for (_, exp), qv in zip(QUERIES, q_vecs)
    ]

    thresholds = {}
    for th in (0.15, 0.25, 0.35, 0.45, 0.55):
        runs = [
            (exp, retrieve_semantic_chunks(db, uid, None, "library", qv, top_k=3, min_score=th, expected_model_name=emb.model_name))
            for (_, exp), qv in zip(QUERIES, q_vecs)
        ]
        thresholds[str(th)] = _score_run(runs, k=3)

    report = {
        "evaluation_id": "rag_eval_08d",
        "corpus_chunks": len(CORPUS),
        "corpus_sha256": hashlib.sha256("\n".join(CORPUS).encode("utf-8")).hexdigest(),
        "model": emb.model_name,
        "dimension": 384,
        "timing": {"warm_load_s": load_s, "index_30_chunks_s": idx_s, "avg_query_embed_ms": q_embed_ms},
        "keyword_metrics": _score_run(kw_runs, k=3),
        "semantic_metrics_at_0_25": _score_run(sem_default, k=3),
        "threshold_analysis": thresholds,
    }

    out_dir = Path("evaluations/rag_eval_08d")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "report.json"
    out_file.write_text(json.dumps(report, indent=2), encoding="utf-8")
    db.close()
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
