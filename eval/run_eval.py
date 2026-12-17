import asyncio
import json
import os
import sys
import time
import urllib.request

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

from app.rag import get_embedding, retrieve_hybrid_chunks

API_CHAT_URL = "http://localhost:8000/api/chat"
TEST_FILE = os.path.join(os.path.dirname(__file__), "test_questions.json")

def measure_streaming_chat(query: str) -> tuple[str, float, float]:
    payload = json.dumps({"query": query}).encode("utf-8")
    req = urllib.request.Request(
        API_CHAT_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    start_time = time.perf_counter()
    ttft = None
    tokens = []

    with urllib.request.urlopen(req, timeout=60) as resp:
        for raw_line in resp:
            line = raw_line.decode("utf-8").strip()
            if not line.startswith("data: "):
                continue
            data_str = line.replace("data: ", "", 1)
            if data_str == "[DONE]":
                break
            parsed = json.loads(data_str)
            if "token" in parsed:
                if ttft is None:
                    ttft = time.perf_counter() - start_time
                tokens.append(parsed["token"])

    total_time = time.perf_counter() - start_time
    return "".join(tokens), (ttft or total_time), total_time

async def run_benchmark():
    with open(TEST_FILE, "r", encoding="utf-8") as f:
        test_cases = json.load(f)

    total = len(test_cases)
    retrieval_hits = 0
    keyword_hits = 0
    citation_hits = 0
    ttft_list = []

    print(f"Running RAG Evaluation on {total} test queries...\n")

    for idx, case in enumerate(test_cases, start=1):
        q = case["question"]
        exp_doc = case.get("expected_doc")
        exp_page = case.get("expected_page")
        exp_kw = case.get("expected_keyword", "").lower()

        # 1. Evaluate Hybrid Retrieval (Top-5 Multi-Doc Hit Rate)
        q_emb = await get_embedding(q)
        chunks = retrieve_hybrid_chunks(q, q_emb, top_k=5)
        retrieved_pairs = [(c["doc_name"], c["page_number"]) for c in chunks]

        if exp_page is None or (exp_doc, exp_page) in retrieved_pairs:
            retrieval_hits += 1
            r_status = "PASS"
        else:
            r_status = f"MISS (got {retrieved_pairs})"

        # 2. Evaluate End-to-End Streaming Generation & Latency
        answer, ttft, total_t = measure_streaming_chat(q)
        ttft_list.append(ttft)

        clean_answer = " ".join(answer.lower().split())
        has_kw = exp_kw in clean_answer
        has_citation = ("page " in clean_answer) or (exp_page is None)

        if has_kw:
            keyword_hits += 1
        if has_citation:
            citation_hits += 1

        print(f"[{idx}/{total}] Q: {q}")
        print(
            f"   Retrieval: {r_status} | Keyword: {'PASS' if has_kw else 'FAIL'} | "
            f"Citation: {'PASS' if has_citation else 'FAIL'} | TTFT: {ttft:.2f}s"
        )
        if not has_kw:
            print(f"   -> Answer preview: {answer[:140]!r}")

        await asyncio.sleep(4)

    avg_ttft = sum(ttft_list) / total if total else 0
    print("\n" + "=" * 55)
    print("BENCHMARK SUMMARY (Copy to README.md)")
    print("=" * 55)
    print(f"Total Queries Evaluated  : {total}")
    print(f"Top-5 Retrieval Hit Rate : {(retrieval_hits / total) * 100:.1f}% ({retrieval_hits}/{total})")
    print(f"Answer Accuracy (Keyword): {(keyword_hits / total) * 100:.1f}% ({keyword_hits}/{total})")
    print(f"Citation Compliance Rate : {(citation_hits / total) * 100:.1f}% ({citation_hits}/{total})")
    print(f"Avg Time-to-First-Token  : {avg_ttft:.2f}s")
    print("=" * 55)

if __name__ == "__main__":
    asyncio.run(run_benchmark())
