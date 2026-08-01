
import json
import pandas as pd
from pathlib import Path
from datetime import datetime


class TTExporter:
    def __init__(self, output_dir: str = "tt_output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.timestamp  = datetime.now().strftime("%Y%m%d_%H%M%S")

    def _flatten(self, data: dict) -> list[dict]:
        rows = []
        for section, offers in data.items():
            for offer in offers:
                rows.append({
                    "section":     section.replace("#", ""),
                    "title":       offer.get("title", ""),
                    "description": offer.get("description", ""),
                    "price":       offer.get("price", ""),
                    "features":    " | ".join(offer.get("features", [])),
                    "badge":       offer.get("badge", ""),
                    "link":        offer.get("link", ""),
                    "raw_text":    offer.get("raw_text", ""),
                })
        return rows

    def to_json(self, data: dict, filename: str = None) -> str:
        filename = filename or f"tt_b2b_offers_{self.timestamp}.json"
        path     = self.output_dir / filename
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        total = sum(len(v) for v in data.values())
        print(f"[+] JSON : {path} ({total} offres)")
        return str(path)

    def to_csv(self, data: dict, filename: str = None) -> str:
        filename = filename or f"tt_b2b_offers_{self.timestamp}.csv"
        path     = self.output_dir / filename
        df       = pd.DataFrame(self._flatten(data))
        df.to_csv(path, index=False, encoding="utf-8-sig")
        print(f"[+] CSV  : {path} ({len(df)} lignes)")
        return str(path)

    def to_excel(self, data: dict, filename: str = None) -> str:
        filename = filename or f"tt_b2b_offers_{self.timestamp}.xlsx"
        path     = self.output_dir / filename
        with pd.ExcelWriter(path, engine="openpyxl") as writer:
            for section, offers in data.items():
                if not offers:
                    continue
                sheet = section.replace("#", "")[:31]
                df    = pd.DataFrame(offers)
                if "features" in df.columns:
                    df["features"] = df["features"].apply(
                        lambda x: " | ".join(x) if isinstance(x, list) else x
                    )
                df.to_excel(writer, sheet_name=sheet, index=False)
                print(f"  [+] Onglet '{sheet}' : {len(offers)} offres")
        print(f"[+] Excel : {path}")
        return str(path)

    def summary(self, data: dict):
        print("\n" + "="*50)
        print("   RÉSUMÉ TUNISIE TELECOM B2B")
        print("="*50)
        total = 0
        for section, offers in data.items():
            total += len(offers)
            print(f"  {section:<12} → {len(offers)} offres")
            for o in offers[:2]:
                title = o.get("title") or o.get("raw_text", "")[:60]
                print(f"    • {title}")
        print(f"\n  TOTAL : {total} offres")
        print("="*50)

    def export_all(self, data: dict) -> dict:
        paths = {
            "json":  self.to_json(data),
            "csv":   self.to_csv(data),
            "excel": self.to_excel(data),
        }
        self.summary(data)
        return paths