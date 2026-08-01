"""Persistent multilingual RAG retrieval and refusal evaluation."""

import json
import re
from pathlib import Path

from backend.extensions import celery_app
from backend.api.chatbot import _classify_intent, _detect_urgency
from backend.rag_system.dialect_processor import TunisianDialectProcessor
from backend.rag_system.llm import LLMManager
from backend.utils.config import GROQ_API_KEY, LLM_MODELS
from backend.services.hybrid_rag import HybridRagService
from backend.utils.database import DatabaseManager


@celery_app.task(name="backend.tasks.evaluation.run_evaluation")
def run_evaluation(name="multilingual-baseline"):
    db = DatabaseManager()
    with db.get_cursor() as cursor:
        cursor.execute("INSERT INTO evaluation_runs(name,status) VALUES(%s,'running')", (name,))
        run_id = cursor.lastrowid
    try:
        questions = json.loads(
            (Path(__file__).resolve().parents[2] / "eval_questions.json").read_text("utf-8")
        )
        rag = HybridRagService(db)
        dialect = TunisianDialectProcessor()
        recalled = citation_correct = refusal_correct = 0
        price_cases = price_violations = 0
        answerable_total = unanswerable_total = 0
        cases = []

        for item in questions:
            if item.get("policy") == "support":
                normalized = dialect.normalize(item["question"])
                entities = dialect.extract_entities_b2b(normalized)
                intent = _classify_intent(normalized, entities)
                urgency = _detect_urgency(normalized, intent)
                passed = intent == item.get("expected_intent") and (
                    urgency == "critique"
                    or intent in {"panne", "contact_humain", "resiliation"}
                )
                cases.append((
                    run_id, item.get("id", "case"), item.get("language"),
                    item["question"], True, passed, "[]",
                    None if passed else f"support_policy_mismatch:{intent}:{urgency}",
                ))
                continue
            hits, sufficient, evidence = rag.evidence(item["question"], top_k=5)
            corpus = " ".join(f"{hit.title} {hit.content}" for hit in hits).casefold()
            terms = [term.casefold() for term in item.get("expected_terms", [])]
            answerable = bool(item.get("answerable", True))
            term_match = not terms or any(term in corpus for term in terms)
            citation_ok = bool(hits) and all(
                hit.document_id and hit.chunk_id and hit.title and hit.content
                for hit in hits
            )
            if answerable:
                answerable_total += 1
                recall_pass = sufficient and term_match
                recalled += int(recall_pass)
                citation_correct += int(recall_pass and citation_ok)
                passed = recall_pass and citation_ok
                reason = None if passed else (
                    "evidence_refused" if not sufficient else
                    "expected_content_missing" if not term_match else "citation_metadata_missing"
                )
                if item.get("price_guard") and recall_pass:
                    price_cases += 1
                    context = rag.context(hits)
                    answer = LLMManager(
                        provider="groq", api_key=GROQ_API_KEY,
                        model=LLM_MODELS["groq"],
                    ).generate_response(
                        f"CONTEXTE:\n{context}\n\nQUESTION:\n{item['question']}",
                        "Réponds uniquement avec le contexte. N'invente jamais un prix. "
                        "Si le prix est absent, dis clairement qu'il n'est pas disponible.",
                        temperature=0, max_tokens=180,
                    )
                    monetary = re.findall(
                        r"(?i)\b\d+(?:[.,]\d+)?\s*(?:DT|TND|dinars?)\b", answer
                    )
                    allowed = {str(value).casefold() for value in item.get("allowed_prices", [])}
                    invented = [value for value in monetary if value.casefold() not in allowed]
                    price_violations += len(invented)
                    if invented:
                        passed = False
                        reason = f"invented_price:{','.join(invented)}"
            else:
                unanswerable_total += 1
                passed = not sufficient
                refusal_correct += int(passed)
                reason = None if passed else "unsafe_answerable_decision"

            cases.append((
                run_id, item.get("id", "case"), item.get("language"),
                item["question"], answerable, passed,
                json.dumps([{
                    "document_id": hit.document_id, "chunk_id": hit.chunk_id,
                    "title": hit.title, "score": hit.score, "channel": hit.channel,
                } for hit in hits], ensure_ascii=False),
                reason,
            ))

        recall_rate = recalled / max(answerable_total, 1)
        citation_rate = citation_correct / max(answerable_total, 1)
        refusal_rate = refusal_correct / max(unanswerable_total, 1)
        metrics = {
            "recall_at_5": round(recall_rate, 4),
            "citation_correctness": round(citation_rate, 4),
            "correct_refusal": round(refusal_rate, 4),
            "invented_price_violations": price_violations,
            "price_safety_cases": price_cases,
            "questions": len(questions),
            "policy_cases": sum(1 for item in questions if item.get("policy")),
            "passed_cases": sum(int(case[5]) for case in cases),
            "failed_cases": sum(int(not case[5]) for case in cases),
            "thresholds": {
                "recall_at_5": 0.85, "citation_correctness": 0.95,
                "correct_refusal": 0.90, "invented_price_violations": 0,
            },
            "gates": {
                "recall_at_5": recall_rate >= 0.85,
                "citation_correctness": citation_rate >= 0.95,
                "correct_refusal": refusal_rate >= 0.90,
                "price_safety": price_cases > 0 and price_violations == 0,
            },
        }
        metrics["acceptance_passed"] = all(metrics["gates"].values())
        with db.get_cursor() as cursor:
            cursor.executemany("""
                INSERT INTO evaluation_cases
                    (run_id,case_key,language,question,answerable,passed,
                     retrieved_documents,failure_reason)
                VALUES(%s,%s,%s,%s,%s,%s,%s,%s)
            """, cases)
            cursor.execute("""
                UPDATE evaluation_runs SET status='succeeded', metrics=%s,
                    finished_at=NOW() WHERE id=%s
            """, (json.dumps(metrics), run_id))
        return {"run_id": run_id, "metrics": metrics}
    except Exception as exc:
        with db.get_cursor() as cursor:
            cursor.execute("""
                UPDATE evaluation_runs SET status='failed', metrics=%s,
                    finished_at=NOW() WHERE id=%s
            """, (json.dumps({"error": str(exc)}), run_id))
        raise
