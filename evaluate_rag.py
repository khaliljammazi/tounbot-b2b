"""Evaluation simple et mesurable du routage et des reponses TounBot."""
import json
from pathlib import Path
from chatbot_engine import chatbot_engine


def main():
    cases = json.loads(Path("eval_questions.json").read_text(encoding="utf-8"))
    passed = 0
    details = []
    for case in cases:
        result = chatbot_engine.process_message(case["question"])
        response = result["response"].lower()
        terms_ok = all(term.lower() in response for term in case["expected_terms"])
        intent_ok = result["intent"] == case["expected_intent"]
        ok = terms_ok and intent_ok
        passed += int(ok)
        details.append({
            "question": case["question"], "passed": ok,
            "intent": result["intent"], "intent_ok": intent_ok,
            "expected_terms_found": terms_ok
        })
    print(json.dumps({
        "score": round(passed * 100 / len(cases), 1),
        "passed": passed, "total": len(cases), "details": details
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
