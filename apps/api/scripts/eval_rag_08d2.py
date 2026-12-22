"""Expanded RAG robustness benchmark (08D.2): 100 chunks, 60 queries (20 unrelated).

Preserves the original 08D benchmark unchanged. Writes results to
apps/api/evaluations/rag_eval_08d2/report.json.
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

# 10 subjects x 10 chunks = 100 chunks
CORPUS = [
    # 1. Computer Science (1-10)
    "A central processing unit fetches, decodes, and executes machine instructions.",
    "Hash tables offer average constant-time lookup using a hash function and buckets.",
    "Binary search locates an item in a sorted array in logarithmic time.",
    "Deadlock occurs when processes wait cyclically for locked resources.",
    "Garbage collection automatically reclaims unreachable heap memory.",
    "B-trees are balanced search trees widely used in database storage indexes.",
    "TCP provides reliable ordered byte-stream delivery with congestion control.",
    "UDP sends connectionless datagrams with lower overhead and no delivery guarantee.",
    "Virtual memory maps process virtual addresses to physical RAM frames via page tables.",
    "A compiler translates high-level source code into lower-level machine instructions.",
    # 2. Cybersecurity (11-20)
    "Multi-factor authentication protects accounts using a second verification factor.",
    "Cross-site request forgery tricks an authenticated browser into unintended actions.",
    "Argon2id is a memory-hard password hashing algorithm resistant to GPU cracking.",
    "TLS encrypts network traffic in transit to prevent eavesdropping and tampering.",
    "Least privilege restricts every user and service to minimal required permissions.",
    "SQL injection inserts malicious query syntax through unsanitized user input.",
    "XSS executes attacker-controlled script inside a victim's web browser session.",
    "Rate limiting throttles repeated requests to mitigate brute-force and abuse.",
    "A firewall filters inbound and outbound network packets based on security rules.",
    "Zero-trust architecture continuously verifies identity and device posture per request.",
    # 3. Mathematics (21-30)
    "A prime number is an integer greater than one divisible only by one and itself.",
    "The Pythagorean theorem states a squared plus b squared equals c squared.",
    "A derivative measures the instantaneous rate of change of a function.",
    "Matrix multiplication is associative but not generally commutative.",
    "Bayes theorem updates hypothesis probability after observing new evidence.",
    "An eigenvalue scales an eigenvector without changing its direction under a matrix.",
    "The integral of a function represents the signed area under its curve.",
    "Standard deviation quantifies dispersion of data points around the mean.",
    "A logarithm is the inverse operation of exponentiation.",
    "The Fibonacci sequence sums the two preceding numbers to form the next.",
    # 4. Physics (31-40)
    "Newton's second law states force equals mass multiplied by acceleration.",
    "The speed of light in vacuum is approximately three hundred million meters per second.",
    "Conservation of energy states energy cannot be created or destroyed, only transformed.",
    "Ohm's law relates voltage, current, and resistance as V equals I times R.",
    "Entropy measures the number of microscopic configurations of a thermodynamic system.",
    "Gravity attracts objects with mass toward one another across spacetime.",
    "Sound waves require a physical medium such as air or water to propagate.",
    "Doppler shift changes observed wave frequency due to relative source motion.",
    "Superconductors conduct electricity with zero electrical resistance below a critical temperature.",
    "Refraction bends light rays when passing between media of different refractive indices.",
    # 5. Biology (41-50)
    "Photosynthesis converts sunlight, water, and carbon dioxide into glucose and oxygen.",
    "Mitochondria generate most of a eukaryotic cell's supply of ATP energy.",
    "DNA stores genetic instructions in a double helix of complementary base pairs.",
    "Healthy garden plants need nutrient-rich soil, regular watering, and sunlight.",
    "Vaccines train the immune system to recognize pathogens before severe infection.",
    "Enzymes act as biological catalysts that speed up chemical reactions.",
    "Osmosis is the diffusion of water across a semipermeable membrane.",
    "Ribosomes assemble amino acids into proteins according to mRNA instructions.",
    "Antibiotics target bacterial infections and are ineffective against viruses.",
    "Ecosystems balance producers, consumers, and decomposers in energy flow.",
    # 6. Business (51-60)
    "Gross margin equals revenue minus cost of goods sold divided by revenue.",
    "Customer churn measures the share of subscribers canceling during a period.",
    "Cash flow tracks actual money entering and leaving a business over time.",
    "A refund policy defines the time window for returning purchased products.",
    "Product-market fit indicates strong sustained demand in a target segment.",
    "Customer acquisition cost measures total spend to win one paying customer.",
    "Supply chain management coordinates procurement, manufacturing, and logistics.",
    "A SWOT analysis evaluates strengths, weaknesses, opportunities, and threats.",
    "Agile software teams iterate in short sprints with frequent stakeholder feedback.",
    "Service-level agreements define expected uptime and response time commitments.",
    # 7. Finance (61-70)
    "Compound interest earns interest on both principal and previously accrued interest.",
    "Diversification spreads investment risk across uncorrelated asset classes.",
    "Inflation reduces purchasing power of currency over time.",
    "A bond is a fixed-income debt instrument issued by governments or corporations.",
    "Liquidity measures how quickly an asset can be converted to cash.",
    "Balance sheets list assets, liabilities, and shareholders' equity at a point in time.",
    "Yield curves plot bond interest rates across differing maturity dates.",
    "Arbitrage exploits price differences for the same asset across markets.",
    "Market capitalization equals share price multiplied by outstanding shares.",
    "Net present value discounts future cash flows back to today's value.",
    # 8. History (71-80)
    "The printing press accelerated the spread of books during the Renaissance.",
    "The Industrial Revolution shifted manufacturing toward steam-powered factories.",
    "Ancient Mesopotamia developed some of the earliest known writing systems.",
    "The Roman Republic featured elected magistrates and a governing Senate.",
    "The Magna Carta limited the arbitrary power of the English monarch in 1215.",
    "The Silk Road connected trade routes across East Asia, Persia, and Europe.",
    "The Renaissance revived classical art, literature, and scientific inquiry.",
    "The Apollo 11 mission landed the first humans on the moon in 1969.",
    "The Treaty of Westphalia helped shape the modern concept of state sovereignty.",
    "The Suez Canal shortened maritime trade between Europe and Asia.",
    # 9. Geography (81-90)
    "The Pacific Ocean is the largest and deepest oceanic basin on Earth.",
    "Mount Everest is the highest mountain above sea level in the Himalayas.",
    "The Nile and Amazon are among the longest rivers in the world.",
    "Tectonic plate boundaries generate earthquakes, volcanoes, and mountain ranges.",
    "Monsoons bring seasonal wind reversals and heavy rainfall to South Asia.",
    "The Sahara is the largest hot desert in the world across northern Africa.",
    "Latitude measures angular distance north or south of the equator.",
    "Glaciers carve U-shaped valleys as massive ice sheets move downhill.",
    "Coral reefs thrive in warm, shallow, sunlit tropical marine waters.",
    "Estuaries form where freshwater rivers mix with salty ocean tides.",
    # 10. Law & Ethics (91-100)
    "Copyright grants creators exclusive rights over original expressive works.",
    "Patents protect novel inventions for a limited statutory duration.",
    "Informed consent requires explaining risks and benefits before participation.",
    "Due process guarantees fair legal procedures before depriving rights.",
    "Data minimization limits personal data collection to what is strictly necessary.",
    "Trade secrets protect confidential business formulas without public registration.",
    "Open-source licenses define how software may be used, modified, and distributed.",
    "Whistleblower protections shield employees reporting unlawful conduct.",
    "Fiduciary duty obligates trustees to act in their beneficiaries' best interest.",
    "Plagiarism is presenting another person's work or ideas as one's own.",
]

# 40 labeled queries (including multi-chunk relevance) + 20 unrelated queries = 60
QUERIES = [
    ("How does a processor handle instructions?", [1]),
    ("Constant-time dictionary lookup structure", [2]),
    ("Fast search in a sorted list", [3]),
    ("Two processes blocked waiting on each other", [4]),
    ("Automatic heap memory reclamation", [5]),
    ("Balanced tree used for database indexes", [6]),
    ("Reliable ordered network byte stream", [7]),
    ("Low-overhead connectionless packet protocol", [8]),
    ("How virtual addresses map to physical RAM", [9]),
    ("Translating source code into machine code", [10]),
    ("How to prevent unauthorized account logins", [11]),
    ("Stopping forged state-changing browser requests", [12]),
    ("Memory-hard password hashing algorithm", [13]),
    ("Encrypting traffic over a network", [14]),
    ("Restricting permissions to minimum needed", [15]),
    ("Preventing malicious SQL input attacks", [16]),
    ("Running attacker scripts in a browser", [17]),
    ("Throttling abusive repeated API calls", [18]),
    ("Filtering network packets by rules", [19]),
    ("Continuous identity verification per request", [20]),
    ("Integer divisible only by one and itself", [21]),
    ("Right triangle side length theorem", [22]),
    ("Instantaneous rate of change of a function", [23]),
    ("Is matrix multiplication commutative?", [24]),
    ("Updating probability with new evidence", [25]),
    ("Vector direction preserved under scaling", [26]),
    ("Signed area beneath a curve", [27]),
    ("Spread of data around the mean", [28]),
    ("Force mass acceleration law", [31]),
    ("Energy cannot be created or destroyed", [33]),
    ("Voltage current resistance relationship", [34]),
    ("How plants convert sunlight into sugar", [41]),
    ("Organelle producing cellular ATP", [42]),
    ("Double helix genetic storage", [43]),
    ("What helps garden plants grow?", [44]),
    ("Why do vaccines help immunity?", [45]),
    ("Difference between revenue and cost of goods", [51, 53]),
    ("Interest earned on prior interest", [61]),
    ("Spreading investment risk across assets", [62]),
    ("Which treaty shaped modern sovereignty?", [79]),
    # 20 genuinely unrelated queries
    ("Best recipe for chocolate chip cookies", []),
    ("How to tune an acoustic guitar by ear", []),
    ("Rules of offside in association football", []),
    ("How to fold an origami paper crane", []),
    ("Tips for potty training a puppy", []),
    ("Best espresso grind size for dark roast", []),
    ("How to remove red wine stains from carpet", []),
    ("Beginner yoga poses for lower back stretch", []),
    ("How to knit a basic wool scarf", []),
    ("Recommended brush size for watercolor skies", []),
    ("How to change a bicycle inner tube", []),
    ("Packing checklist for a weekend camping trip", []),
    ("How to keep cut tulips fresh longer", []),
    ("Basic chess opening principles for beginners", []),
    ("How to season a cast iron skillet", []),
    ("Steps to repot a fiddle leaf fig tree", []),
    ("How to clean muddy hiking boots", []),
    ("Best way to scramble fluffy eggs", []),
    ("How to replace a car windshield wiper", []),
    ("Tips for training for a first 5K run", []),
]


def _score(runs: list[tuple[list[int], list[dict]]], k: int) -> dict:
    labeled = [(exp, h) for exp, h in runs if exp]
    unrel = [h for exp, h in runs if not exp]
    hits_k = 0
    rr_sum = 0.0
    p_sum = 0.0
    r_sum = 0.0
    for exp, res in labeled:
        top = [x["chunk_index"] for x in res[:k]]
        matched = [c for c in top if c in exp]
        if matched:
            hits_k += 1
            rank = next(i + 1 for i, c in enumerate(top) if c in exp)
            rr_sum += 1.0 / rank
        p_sum += len(matched) / k
        r_sum += len(matched) / len(exp)
    n = len(labeled)
    no_res = sum(1 for h in unrel if len(h) == 0)
    return {
        f"hit_rate@{k}": round(hits_k / n, 4),
        f"precision@{k}": round(p_sum / n, 4),
        f"recall@{k}": round(r_sum / n, 4),
        f"mrr@{k}": round(rr_sum / n, 4),
        "unrelated_no_result_accuracy": round(no_res / len(unrel), 4),
        "unrelated_false_positive_rate": round(1.0 - no_res / len(unrel), 4),
    }


def main() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="nova_eval08d2_"))
    eng = create_engine("sqlite:///" + (tmp / "eval.db").as_posix(), connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=eng)
    db = sessionmaker(bind=eng)()

    u = User(full_name="Eval08D2", email="eval08d2@nova.dev", password_hash="x")
    db.add(u)
    db.flush()
    uid = u.id
    d = Document(user_id=uid, object_key=uid + "/c100.txt", filename="c100.txt", detected_format="txt", size_bytes=len("\n".join(CORPUS)), status="ready")
    db.add(d)
    db.flush()
    chunks = [DocumentChunk(document_id=d.id, chunk_index=i + 1, page_number=(i // 10) + 1, text=t) for i, t in enumerate(CORPUS)]
    db.add_all(chunks)
    db.flush()

    t0 = time.monotonic()
    emb = get_embedder()
    emb.embed_texts(["warmup"])
    warm_load_s = round(time.monotonic() - t0, 3)

    t1 = time.monotonic()
    index_document_embeddings(db, d, chunks, emb)
    db.commit()
    idx_s = round(time.monotonic() - t1, 3)

    tq = time.monotonic()
    q_vecs = [emb.embed_texts([q])[0] for q, _ in QUERIES]
    avg_q_ms = round((time.monotonic() - tq) * 1000 / len(QUERIES), 2)

    kw_runs = [(exp, retrieve_chunks(db, uid, None, "library", q, top_k=5)) for q, exp in QUERIES]
    thresholds = {}
    for th in (0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60):
        runs = [
            (exp, retrieve_semantic_chunks(db, uid, None, "library", qv, top_k=5, min_score=th, expected_model_name=emb.model_name))
            for (_, exp), qv in zip(QUERIES, q_vecs)
        ]
        thresholds[f"{th:.2f}"] = {
            "k1": _score(runs, 1),
            "k3": _score(runs, 3),
            "k5": _score(runs, 5),
        }

    report = {
        "evaluation_id": "rag_eval_08d2",
        "corpus_chunks": len(CORPUS),
        "queries_total": len(QUERIES),
        "labeled_queries": 40,
        "unrelated_queries": 20,
        "corpus_sha256": hashlib.sha256("\n".join(CORPUS).encode("utf-8")).hexdigest(),
        "model": emb.model_name,
        "dimension": 384,
        "timing": {"warm_load_s": warm_load_s, "index_100_chunks_s": idx_s, "avg_query_embed_ms": avg_q_ms},
        "keyword": {"k1": _score(kw_runs, 1), "k3": _score(kw_runs, 3), "k5": _score(kw_runs, 5)},
        "semantic_thresholds": thresholds,
    }
    out_dir = Path("evaluations/rag_eval_08d2")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    db.close()
    print(json.dumps({"keyword_k3": report["keyword"]["k3"], "sem_0.25_k3": thresholds["0.25"]["k3"], "sem_0.35_k3": thresholds["0.35"]["k3"], "sem_0.45_k3": thresholds["0.45"]["k3"], "timing": report["timing"]}, indent=2))


if __name__ == "__main__":
    main()
