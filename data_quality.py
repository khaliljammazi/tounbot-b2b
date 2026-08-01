"""Audit reproductible des donnees d'offres avant/apres chargement."""
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from data_loader import DATA_FILE, transform_offers


def audit(path=DATA_FILE):
    source = Path(path)
    raw = json.loads(source.read_text(encoding="utf-8"))
    offers, plans = transform_offers(raw)
    ids = Counter(item["offer_id"] for item in offers)
    duplicates = sorted(key for key, count in ids.items() if count > 1)
    incomplete = [
        item["offer_id"] for item in offers
        if not item["title"] or not item["description"] or not item["url"]
    ]
    invalid_prices = [
        plan for plan in plans
        if plan["has_plan"] and plan["price"] and plan["price_value"] is None
    ]
    suspicious_prices = [
        plan["offer_id"] for plan in plans
        if plan["price_value"] is not None and plan["price_value"] <= 0
    ]
    return {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "source_modified_at": datetime.fromtimestamp(
            source.stat().st_mtime, timezone.utc
        ).isoformat(),
        "raw_count": len(raw),
        "valid_offers": len(offers),
        "plans": len(plans),
        "duplicate_offer_ids": duplicates,
        "incomplete_offers": incomplete,
        "invalid_price_rows": len(invalid_prices),
        "suspicious_price_offer_ids": suspicious_prices,
        "passed": not (duplicates or incomplete or invalid_prices or suspicious_prices),
    }


if __name__ == "__main__":
    print(json.dumps(audit(), ensure_ascii=False, indent=2))
