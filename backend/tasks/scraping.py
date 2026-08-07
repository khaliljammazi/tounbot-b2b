"""Fresh TT scrape with staging, validation and atomic publication."""

import json
import os
import shutil
import sys
from pathlib import Path

import requests

from backend.extensions import celery_app
from backend.utils.database import DatabaseManager


@celery_app.task(name="backend.tasks.scraping.scrape_offers")
def scrape_offers(run_id=None):
    db = DatabaseManager()
    with db.get_cursor() as cursor:
        if run_id:
            cursor.execute(
                "UPDATE scrape_runs SET status='running', started_at=NOW() WHERE id=%s",
                (run_id,),
            )
        else:
            cursor.execute("INSERT INTO scrape_runs(status) VALUES('running')")
            run_id = cursor.lastrowid

    root = Path(__file__).resolve().parents[2]
    scraper_root = root / "tt_scraper" / "tt_scraper"
    sys.path.insert(0, str(scraper_root))
    data_root = Path(os.getenv("SCRAPE_DATA_DIR", "/data"))
    staging = data_root / f"staging-{run_id}"
    staging.mkdir(parents=True, exist_ok=False)
    raw_dir = staging / "raw_html"
    raw_dir.mkdir()
    published = data_root / "latest.json"
    backup = data_root / "previous.json"

    try:
        from src.discovery import TTOfferDiscovery
        from src.parser import TTOfferParser
        from src.scraper import TunisieTelecomScraper

        urls = TTOfferDiscovery().discover()
        if len(urls) < 5:
            raise RuntimeError(f"Discovery returned only {len(urls)} offer URLs")
        source_available = False
        source_errors = []
        for item in urls[:2]:
            try:
                response = requests.get(
                    item["url"],
                    headers={"User-Agent": "TounBot-Knowledge-Refresh/1.0"},
                    timeout=(6, 12),
                    stream=True,
                    verify=False,
                )
                source_available = response.status_code < 500
                response.close()
                if source_available:
                    break
            except requests.RequestException as exc:
                source_errors.append(type(exc).__name__)
        if not source_available:
            raise RuntimeError(
                "Source officielle Tunisie Telecom indisponible depuis le VPS. "
                "Le dernier index RAG valide reste actif. Vérifications: "
                + ", ".join(source_errors or ["réponse HTTP invalide"])
            )

        scraper = TunisieTelecomScraper(headless=True)
        try:
            raw = scraper.scrape_detail_pages(urls, raw_dir=raw_dir)
        finally:
            scraper.close()

        parsed = [
            TTOfferParser.parse_detail_page(
                html=item["html"], url=item["url"],
                category=item.get("category", ""),
                subcategory=item.get("subcategory", ""),
                sub_subcategory=item.get("sub_subcategory", ""),
            )
            for item in raw
            if item.get("html") and not item.get("status", "").startswith("error")
        ]
        valid = [
            item for item in parsed
            if item.get("title") and item.get("url") and item.get("description")
        ]
        ratio = len(valid) / max(len(urls), 1)
        if len(valid) < 5 or ratio < 0.50:
            raise RuntimeError(
                f"Scrape validation failed: {len(valid)}/{len(urls)} valid offers"
            )

        candidate = staging / "tt_offers_parsed.json"
        candidate.write_text(
            json.dumps(valid, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        if published.exists():
            shutil.copy2(published, backup)
        os.replace(candidate, published)
        with db.get_cursor() as cursor:
            cursor.execute(
                """
                UPDATE scrape_runs SET status='succeeded', discovered_count=%s,
                    scraped_count=%s, output_path=%s, finished_at=NOW()
                WHERE id=%s
                """, (len(urls), len(valid), str(published), run_id)
            )
        return {
            "run_id": run_id, "discovered": len(urls), "scraped": len(valid),
            "output_path": str(published), "success_ratio": ratio,
        }
    except Exception as exc:
        with db.get_cursor() as cursor:
            cursor.execute(
                """
                UPDATE scrape_runs SET status='failed', error_message=%s,
                    finished_at=NOW() WHERE id=%s
                """, (str(exc)[:1000], run_id)
            )
        raise
    finally:
        shutil.rmtree(staging, ignore_errors=True)
