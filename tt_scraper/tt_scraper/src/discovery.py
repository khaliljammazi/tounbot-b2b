import json
import re
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from pathlib import Path
from urllib.parse import urljoin, urlparse


class TTOfferDiscovery:
    """Découvre toutes les URLs d'offres du site Tunisie Telecom Entreprise."""

    BASE_URL = "https://www.tunisietelecom.tn"
    START_URL = "https://www.tunisietelecom.tn/entreprise/"

    # Patterns de pages d'offres à conserver
    OFFER_PATTERNS = [
        r"^/entreprise/business-solutions/[^/]+/[^/]+/[^/]+/$",
        r"^/entreprise/business-solutions/[^/]+/[^/]+/$",
        r"^/entreprise/advanced-solutions/[^/]+/[^/]+/$",
        r"^/entreprise/smart-solutions/[^/]+/[^/]+/$",
    ]

    def __init__(self, verify_ssl: bool = False):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
            )
        })
        retry = Retry(
            total=1,
            connect=1,
            read=1,
            backoff_factor=0.5,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=frozenset({"GET"}),
        )
        self.session.mount("https://", HTTPAdapter(max_retries=retry))
        self.verify_ssl = verify_ssl

    def _is_offer_url(self, path: str) -> bool:
        """Vérifie si un chemin correspond à une page d'offre détail."""
        for pattern in self.OFFER_PATTERNS:
            if re.match(pattern, path):
                return True
        return False

    def _categorize(self, path: str) -> dict:
        """Déduit la catégorie et sous-catégorie depuis le chemin."""
        parts = [p for p in path.split("/") if p]
        # parts exemple: ['entreprise', 'business-solutions', 'mobile', 'corporate', 'privilege']
        category = parts[1] if len(parts) > 1 else ""
        subcategory = parts[2] if len(parts) > 2 else ""
        sub_subcategory = parts[3] if len(parts) > 3 else ""
        offer_slug = parts[-1]
        offer_name = offer_slug.replace("-", " ").replace("_", " ").title()
        return {
            "category": category.replace("-", " ").title(),
            "subcategory": subcategory.replace("-", " ").title(),
            "sub_subcategory": sub_subcategory.replace("-", " ").title(),
            "offer_slug": offer_slug,
            "offer_name": offer_name,
        }

    def discover(self) -> list[dict]:
        """Récupère et filtre les liens d'offres depuis la page d'accueil entreprise."""
        print(f"[*] Découverte des offres depuis {self.START_URL}")
        errors = []
        resp = None
        for start_url in (
            self.START_URL,
            "https://tunisietelecom.tn/entreprise/",
        ):
            try:
                resp = self.session.get(
                    start_url,
                    verify=self.verify_ssl,
                    timeout=(6, 15),
                )
                resp.raise_for_status()
                self.START_URL = str(resp.url)
                break
            except requests.RequestException as exc:
                errors.append(f"{start_url}: {exc}")
        if resp is None:
            seed_path = Path(__file__).resolve().parents[1] / "tt_output" / "tt_offer_urls.json"
            if seed_path.is_file():
                seeded = json.loads(seed_path.read_text(encoding="utf-8"))
                if len(seeded) >= 5:
                    print(
                        "[!] Page de découverte indisponible ; collecte fraîche "
                        f"lancée depuis {len(seeded)} URLs officielles connues."
                    )
                    return seeded
            raise RuntimeError(
                "Le site Tunisie Telecom est temporairement injoignable et aucune "
                "liste d'URLs officielle de secours n'est disponible. Le dernier "
                "jeu de données valide a été conservé. Détails: " + " | ".join(errors)
            )
        html = resp.text

        # Extraction de tous les href absolus
        seen = set()
        offers = []
        for href in re.findall(r'href="([^"]+)"', html):
            href = href.strip()
            if not href or href.startswith(("#", "http", "mailto:", "tel:")):
                continue
            full_url = urljoin(self.START_URL, href)
            parsed = urlparse(full_url)
            if parsed.netloc != "www.tunisietelecom.tn":
                continue
            path = parsed.path
            if not path.endswith("/"):
                path += "/"
            if not self._is_offer_url(path):
                continue
            if path in seen:
                continue
            seen.add(path)
            info = self._categorize(path)
            info["url"] = f"https://www.tunisietelecom.tn{path}"
            offers.append(info)

        offers.sort(key=lambda x: (x["category"], x["subcategory"], x["offer_name"]))
        print(f"[+] {len(offers)} pages d'offres découvertes")
        return offers

    def save(self, offers: list[dict], output_dir: str = "tt_output") -> Path:
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        path = out / "tt_offer_urls.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(offers, f, ensure_ascii=False, indent=2)
        print(f"[+] URLs sauvegardées : {path}")
        return path


if __name__ == "__main__":
    disc = TTOfferDiscovery()
    offers = disc.discover()
    disc.save(offers)
