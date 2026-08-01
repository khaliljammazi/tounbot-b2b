import os
import re
import time
import random
from pathlib import Path
from urllib.parse import urlparse

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from selenium.common.exceptions import NoSuchElementException, TimeoutException
import webdriver_manager.chrome # type: ignore


class TunisieTelecomScraper:
    BASE_URL = "https://www.tunisietelecom.tn/entreprise/business-solutions/"
    SECTIONS = ["#Mobile", "#Fixe", "#Internet", "#Cloud"]

    def __init__(self, headless: bool = False):
        self.driver = self._init_driver(headless)
        self.wait   = WebDriverWait(self.driver, 30)

    def _init_driver(self, headless: bool) -> webdriver.Chrome:
        options = webdriver.ChromeOptions()
        if headless:
            options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--window-size=1920,1080")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--disable-infobars")
        options.add_argument("--disable-notifications")
        options.add_argument("--lang=fr-FR")
        options.add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
        options.add_experimental_option("useAutomationExtension", False)
        options.add_argument(
            "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        )
        configured_driver = os.getenv("CHROMEDRIVER_PATH", "")
        if configured_driver and Path(configured_driver).exists():
            service = Service(configured_driver)
            options.binary_location = os.getenv("CHROME_BINARY", "/usr/bin/chromium")
        else:
            service = Service(webdriver_manager.chrome.ChromeDriverManager().install())
        driver  = webdriver.Chrome(service=service, options=options)
        page_timeout = max(
            10,
            int(os.getenv("SCRAPER_PAGE_TIMEOUT_SECONDS", "30"))
        )
        driver.set_page_load_timeout(page_timeout)
        driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
            "source": """
                Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                Object.defineProperty(navigator, 'plugins',   {get: () => [1,2,3,4,5]});
                Object.defineProperty(navigator, 'languages', {get: () => ['fr-FR','fr','en-US','en']});
                window.chrome = { runtime: {} };
            """
        })
        return driver

    def clear_cookies(self):
        try:
            self.driver.delete_all_cookies()
            print("[*] Cookies effacés.")
        except Exception as e:
            print(f"[!] Erreur cookies : {e}")

    def _scroll_slowly(self):
        height = self.driver.execute_script("return document.body.scrollHeight")
        for y in range(0, height, 300):
            self.driver.execute_script(f"window.scrollTo(0, {y});")
            time.sleep(0.15)
        time.sleep(1)
        self.driver.execute_script("window.scrollTo(0, 0);")

    def _dismiss_overlay(self):
        for sel in ["button[class*='close']", "button[class*='accept']", "[id*='cookie'] button"]:
            try:
                btn = WebDriverWait(self.driver, 3).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, sel))
                )
                btn.click()
                time.sleep(0.5)
            except Exception:
                pass

    # ------------------------------------------------------------------
    # Méthodes héritées (landing page par sections)
    # ------------------------------------------------------------------
    def _click_tab(self, anchor: str) -> bool:
        for sel in [
            f"a[href='{anchor}']",
            f"[data-target='{anchor}']",
            f"a[href*='{anchor[1:]}']"
        ]:
            try:
                tab = WebDriverWait(self.driver, 6).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, sel))
                )
                ActionChains(self.driver).move_to_element(tab).click().perform()
                time.sleep(random.uniform(2, 3))
                print(f"[+] Onglet {anchor} cliqué.")
                return True
            except Exception:
                continue
        print(f"[!] Onglet {anchor} introuvable.")
        return False

    def _extract_section_js(self, anchor: str) -> list[dict]:
        section_id = anchor.replace("#", "")
        return self.driver.execute_script(f"""
            var results = [];
            var section = document.querySelector('#{section_id}') ||
                          document.querySelector('[id*="{section_id}"]');
            if (!section) return [{{'error': 'Section introuvable', 'section': '{section_id}'}}];

            var seen = {{}};
            var cards = section.querySelectorAll(
                'article, .offer, .card, .pack, .tarif, .product, .solution, ' +
                '[class*="offer"], [class*="card"], [class*="pack"], [class*="tarif"]'
            );

            if (cards.length === 0) {{
                return [{{
                    section: '{section_id}',
                    raw_text: section.innerText.trim().substring(0, 2000),
                    links: Array.from(section.querySelectorAll('a')).map(a => ({{
                        text: a.innerText.trim(), href: a.href
                    }}))
                }}];
            }}

            cards.forEach(function(card) {{
                var titleEl = card.querySelector('h2,h3,h4,[class*="title"],[class*="name"]');
                var title   = titleEl ? titleEl.innerText.trim() : '';
                if (!title || seen[title]) return;
                seen[title] = true;

                var descEl  = card.querySelector('p,[class*="desc"],[class*="detail"]');
                var priceEl = card.querySelector('[class*="price"],[class*="prix"],[class*="tarif"],[class*="cost"]');
                var linkEl  = card.querySelector('a');
                var badgeEl = card.querySelector('[class*="badge"],[class*="tag"],[class*="promo"]');
                var features = Array.from(card.querySelectorAll('li'))
                    .map(li => li.innerText.trim()).filter(Boolean);

                var link = linkEl ? linkEl.href : '';

                results.push({{
                    section:     '{section_id}',
                    title:       title,
                    description: descEl  ? descEl.innerText.trim()  : '',
                    price:       priceEl ? priceEl.innerText.trim() : '',
                    features:    features,
                    badge:       badgeEl ? badgeEl.innerText.trim() : '',
                    link:        link
                }});
            }});
            return results;
        """)

    def scrape_section(self, anchor: str = "#Mobile") -> list[dict]:
        clicked = self._click_tab(anchor)
        if not clicked:
            self.driver.get(self.BASE_URL + anchor)
            time.sleep(3)
        self._scroll_slowly()
        offers = self._extract_section_js(anchor)
        for o in offers:
            o["section"] = anchor
        print(f"[+] {anchor} : {len(offers)} offres extraites.")
        return offers

    def scrape_all_sections(self, sections: list[str] = None) -> dict:
        sections = sections or self.SECTIONS
        self.clear_cookies()
        all_data = {}

        self.driver.get(self.BASE_URL)
        time.sleep(random.uniform(4, 6))
        print(f"[+] Page chargée : {self.driver.title}")
        self._dismiss_overlay()
        self._scroll_slowly()

        for anchor in sections:
            print(f"\n[*] Section : {anchor}")
            all_data[anchor] = self.scrape_section(anchor)
            time.sleep(random.uniform(1, 2))

        return all_data

    def get_page_ids(self) -> list[str]:
        self.driver.get(self.BASE_URL)
        time.sleep(5)
        return self.driver.execute_script(
            "return Array.from(document.querySelectorAll('[id]')).map(e => e.id).filter(Boolean);"
        )

    def get_page_classes(self) -> list[str]:
        self.driver.get(self.BASE_URL)
        time.sleep(5)
        return self.driver.execute_script("""
            var classes = new Set();
            document.querySelectorAll('*').forEach(el => {
                el.classList.forEach(c => classes.add(c));
            });
            return Array.from(classes).slice(0, 200);
        """)

    # ------------------------------------------------------------------
    # Nouvelles méthodes : scraping de pages détail
    # ------------------------------------------------------------------
    def fetch_detail_page(self, url: str, raw_dir: Path = None) -> str:
        """Charge une page détail, scrolle et retourne le HTML brut."""
        self.driver.get(url)
        time.sleep(random.uniform(3, 5))
        self._dismiss_overlay()
        self._scroll_slowly()
        html = self.driver.page_source

        if raw_dir is not None:
            raw_dir = Path(raw_dir)
            raw_dir.mkdir(parents=True, exist_ok=True)
            slug = urlparse(url).path.strip("/").replace("/", "_")
            filename = f"{slug}.html"
            (raw_dir / filename).write_text(html, encoding="utf-8")

        return html

    def scrape_detail_pages(self, urls: list[dict], raw_dir: Path = None,
                            delay: tuple = (2, 4)) -> list[dict]:
        """
        Scrape une liste de pages détail.
        urls : liste de dict avec au moins 'url', 'category', 'subcategory', etc.
        """
        results = []
        total = len(urls)
        max_consecutive_failures = max(
            1,
            int(os.getenv("SCRAPER_MAX_CONSECUTIVE_FAILURES", "4"))
        )
        consecutive_failures = 0
        for idx, info in enumerate(urls, 1):
            url = info["url"]
            print(f"\n[*] [{idx}/{total}] {url}")
            try:
                html = self.fetch_detail_page(url, raw_dir=raw_dir)
                results.append({
                    **info,
                    "html": html,
                    "status": "ok"
                })
                consecutive_failures = 0
            except Exception as e:
                print(f"[!] Erreur sur {url} : {e}")
                consecutive_failures += 1
                results.append({
                    **info,
                    "html": "",
                    "status": f"error: {e}"
                })
                try:
                    self.driver.execute_script("window.stop();")
                except Exception:
                    pass
                if consecutive_failures >= max_consecutive_failures:
                    print(
                        "[!] Arrêt automatique du scraping après "
                        f"{consecutive_failures} échecs consécutifs."
                    )
                    break
            if idx < total:
                time.sleep(random.uniform(*delay))
        return results

    def close(self):
        self.driver.quit()
