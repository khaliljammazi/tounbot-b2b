import json
import re
from pathlib import Path

import pandas as pd


class TTOfferETL:
    """Pipeline ETL pour nettoyer et normaliser les offres Tunisie Telecom."""

    def __init__(self, output_dir: str = "tt_output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.processed_dir = self.output_dir / "processed"
        self.processed_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _clean_text(text) -> str:
        if not isinstance(text, str):
            return ""
        text = re.sub(r"\s+", " ", text)
        text = text.replace("\xa0", " ")
        return text.strip()

    @staticmethod
    def _extract_price_numeric(price_str: str) -> float:
        """Extrait la valeur numérique d'un prix (ex: '21 DT HT' -> 21.0)."""
        if not price_str:
            return None
        match = re.search(r"(\d+(?:[.,]\d+)?)", price_str.replace(",", "."))
        if match:
            return float(match.group(1))
        return None

    @staticmethod
    def _extract_data_gb(data_str: str) -> float:
        """Extrait la quantité de data en Go (ex: '4 Go' -> 4.0, '500 Mo' -> 0.5)."""
        if not data_str:
            return None
        match = re.search(r"(\d+(?:[.,]\d+)?)\s*(go|gb|mo|mb)", data_str.lower())
        if match:
            val = float(match.group(1).replace(",", "."))
            unit = match.group(2)
            if unit in ("mo", "mb"):
                val = val / 1024
            return val
        return None

    @staticmethod
    def _extract_voice_min(voice_str: str) -> float:
        """Extrait la quantité de voix en minutes/heures."""
        if not voice_str:
            return None
        # Cherche un nombre suivi de H ou heure
        match = re.search(r"(\d+(?:[.,]\d+)?)\s*h", voice_str.lower())
        if match:
            return float(match.group(1).replace(",", ".")) * 60
        # Cherche un nombre suivi de mn/min
        match = re.search(r"(\d+(?:[.,]\d+)?)\s*(mn|min)", voice_str.lower())
        if match:
            return float(match.group(1).replace(",", "."))
        return None

    def transform(self, raw_data: list[dict]) -> tuple[pd.DataFrame, pd.DataFrame]:
        """
        Transforme les données brutes en deux tables normalisées :
        - offers : une ligne par offre
        - plans : une ligne par forfait/option (peut y en avoir plusieurs par offre)
        """
        offers_rows = []
        plans_rows = []

        for item in raw_data:
            if not item or item.get("status", "").startswith("error"):
                continue

            url = item.get("url", "")
            category = self._clean_text(item.get("category", ""))
            subcategory = self._clean_text(item.get("subcategory", ""))
            sub_subcategory = self._clean_text(item.get("sub_subcategory", ""))
            title = self._clean_text(item.get("title", ""))
            slogan = self._clean_text(item.get("slogan", ""))
            description = self._clean_text(item.get("description", ""))
            advantages = [self._clean_text(a) for a in item.get("advantages", []) if self._clean_text(a)]
            extra_options = [self._clean_text(o) for o in item.get("extra_options", []) if self._clean_text(o)]

            offer_id = f"{category}_{subcategory}_{title}".replace(" ", "_").replace("-", "_")

            offers_rows.append({
                "offer_id": offer_id,
                "title": title,
                "slogan": slogan,
                "category": category,
                "subcategory": subcategory,
                "sub_subcategory": sub_subcategory,
                "description": description,
                "advantages": " | ".join(advantages),
                "advantages_count": len(advantages),
                "extra_options": " | ".join(extra_options),
                "url": url,
            })

            plans = item.get("plans", [])
            if not plans:
                # Offre sans forfait tarifé : on crée quand même une ligne indicative
                plans_rows.append({
                    "offer_id": offer_id,
                    "offer_title": title,
                    "category": category,
                    "subcategory": subcategory,
                    "price": "",
                    "price_value": None,
                    "data": "",
                    "data_gb": None,
                    "voice": "",
                    "voice_min": None,
                    "sms": "",
                    "details": "",
                    "has_plan": False,
                })
            else:
                for plan in plans:
                    price = self._clean_text(plan.get("price", ""))
                    data = self._clean_text(plan.get("data", ""))
                    voice = self._clean_text(plan.get("voice", ""))
                    sms = self._clean_text(plan.get("sms", ""))
                    details = self._clean_text(plan.get("details", ""))

                    plans_rows.append({
                        "offer_id": offer_id,
                        "offer_title": title,
                        "category": category,
                        "subcategory": subcategory,
                        "price": price,
                        "price_value": self._extract_price_numeric(price),
                        "data": data,
                        "data_gb": self._extract_data_gb(data),
                        "voice": voice,
                        "voice_min": self._extract_voice_min(voice),
                        "sms": sms,
                        "details": details,
                        "has_plan": True,
                    })

        offers_df = pd.DataFrame(offers_rows)
        plans_df = pd.DataFrame(plans_rows)
        return offers_df, plans_df

    def run(self, raw_json_path: str):
        with open(raw_json_path, "r", encoding="utf-8") as f:
            raw_data = json.load(f)

        offers_df, plans_df = self.transform(raw_data)

        # Sauvegardes
        offers_csv = self.processed_dir / "tt_offers.csv"
        plans_csv = self.processed_dir / "tt_plans.csv"
        offers_parquet = self.processed_dir / "tt_offers.parquet"
        plans_parquet = self.processed_dir / "tt_plans.parquet"

        offers_df.to_csv(offers_csv, index=False, encoding="utf-8-sig")
        plans_df.to_csv(plans_csv, index=False, encoding="utf-8-sig")
        offers_df.to_parquet(offers_parquet, index=False)
        plans_df.to_parquet(plans_parquet, index=False)

        print(f"[+] ETL terminé : {len(offers_df)} offres, {len(plans_df)} forfaits/options")
        print(f"    CSV offres : {offers_csv}")
        print(f"    CSV plans  : {plans_csv}")

        return offers_df, plans_df


if __name__ == "__main__":
    etl = TTOfferETL()
    etl.run("tt_output/tt_offers_parsed.json")
