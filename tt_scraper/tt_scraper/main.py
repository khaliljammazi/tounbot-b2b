import argparse
import json
from pathlib import Path

from src.scraper import TunisieTelecomScraper
from src.discovery import TTOfferDiscovery
from src.parser import TTOfferParser
from src.etl import TTOfferETL
from src.dashboard_generator import DashboardGenerator


def main():
    parser = argparse.ArgumentParser(
        description="Scraper, ETL et dashboard des offres B2B Tunisie Telecom."
    )
    parser.add_argument(
        "--step",
        choices=["all", "discover", "scrape", "parse", "etl", "dashboard"],
        default="all",
        help="Étape à exécuter (défaut: all)",
    )
    parser.add_argument(
        "--headless", action="store_true", help="Mode headless pour Selenium"
    )
    parser.add_argument("--output-dir", default="tt_output", help="Dossier de sortie")
    parser.add_argument(
        "--urls-file",
        default="tt_output/tt_offer_urls.json",
        help="Fichier de mapping URLs",
    )
    parser.add_argument(
        "--raw-file",
        default="tt_output/tt_offers_raw.json",
        help="Fichier des données brutes",
    )
    parser.add_argument(
        "--dashboard", default="dashboard.html", help="Fichier dashboard de sortie"
    )
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    raw_dir = output_dir / "raw_html"
    raw_dir.mkdir(parents=True, exist_ok=True)

    # 1. Découverte
    if args.step in ("all", "discover"):
        discovery = TTOfferDiscovery()
        urls = discovery.discover()
        discovery.save(urls, output_dir=args.output_dir)

    # 2. Scraping + Parsing
    if args.step in ("all", "scrape"):
        with open(args.urls_file, "r", encoding="utf-8") as f:
            urls = json.load(f)
        scraper = TunisieTelecomScraper(headless=args.headless)
        parsed = []
        try:
            results = scraper.scrape_detail_pages(urls, raw_dir=raw_dir)
            with open(args.raw_file, "w", encoding="utf-8") as f:
                json.dump(results, f, ensure_ascii=False, indent=2)
            print(f"[+] Données brutes sauvegardées : {args.raw_file}")

            for item in results:
                if item.get("status", "").startswith("error") or not item.get("html"):
                    continue
                parsed.append(
                    TTOfferParser.parse_detail_page(
                        html=item["html"],
                        url=item["url"],
                        category=item.get("category", ""),
                        subcategory=item.get("subcategory", ""),
                        sub_subcategory=item.get("sub_subcategory", ""),
                    )
                )
            parsed_path = Path(args.raw_file).with_name("tt_offers_parsed.json")
            with open(parsed_path, "w", encoding="utf-8") as f:
                json.dump(parsed, f, ensure_ascii=False, indent=2)
            print(f"[+] Données parsées sauvegardées : {parsed_path}")
        finally:
            scraper.close()

    # 3. Parsing seul (fichier raw existant)
    if args.step == "parse":
        with open(args.raw_file, "r", encoding="utf-8") as f:
            results = json.load(f)
        parsed = []
        for item in results:
            if item.get("status", "").startswith("error") or not item.get("html"):
                continue
            parsed.append(
                TTOfferParser.parse_detail_page(
                    html=item["html"],
                    url=item["url"],
                    category=item.get("category", ""),
                    subcategory=item.get("subcategory", ""),
                    sub_subcategory=item.get("sub_subcategory", ""),
                )
            )
        parsed_path = Path(args.raw_file).with_name("tt_offers_parsed.json")
        with open(parsed_path, "w", encoding="utf-8") as f:
            json.dump(parsed, f, ensure_ascii=False, indent=2)
        print(f"[+] Données parsées sauvegardées : {parsed_path}")

    # 4. ETL
    if args.step in ("all", "etl"):
        parsed_file = str(Path(args.raw_file).with_name("tt_offers_parsed.json"))
        etl = TTOfferETL(output_dir=args.output_dir)
        etl.run(parsed_file)

    # 5. Dashboard
    if args.step in ("all", "dashboard"):
        gen = DashboardGenerator(output_dir=args.output_dir)
        gen.generate(args.dashboard)


if __name__ == "__main__":
    main()
