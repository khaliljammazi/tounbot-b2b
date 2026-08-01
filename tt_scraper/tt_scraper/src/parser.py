import re
from typing import Optional
from bs4 import BeautifulSoup # type: ignore


class TTOfferParser:
    """Parse le HTML brut des pages détail Tunisie Telecom Entreprise."""

    # ------------------------------------------------------------------
    # Méthodes héritées (landing page par sections)
    # ------------------------------------------------------------------
    @staticmethod
    def parse_section(html: str, section_id: str = "Mobile") -> list[dict]:
        soup = BeautifulSoup(html, "lxml")

        section = (
            soup.find(id=section_id) or
            soup.find(attrs={"id": lambda x: x and section_id.lower() in x.lower()}) or
            soup
        )

        card_selectors = [
            lambda s: s.find_all(class_=lambda c: c and any(
                k in " ".join(c).lower() for k in ["offer", "card", "pack", "tarif", "product", "solution"]
            )),
            lambda s: s.find_all("article"),
            lambda s: s.find_all("li", class_=True),
        ]

        cards = []
        for selector in card_selectors:
            cards = selector(section)
            if cards:
                break

        if cards:
            offers = []
            seen = set()
            for card in cards:
                offer = TTOfferParser._parse_card(card, section_id)
                if offer and offer.get("title") and offer["title"] not in seen:
                    seen.add(offer["title"])
                    offers.append(offer)
            return offers
        else:
            return TTOfferParser._parse_raw(section, section_id)

    @staticmethod
    def _parse_card(card, section_id: str) -> Optional[dict]:
        title = ""
        for tag in ["h2", "h3", "h4", "h5"]:
            el = card.find(tag)
            if el:
                title = el.get_text(strip=True)
                break
        if not title:
            el = card.find(class_=lambda c: c and any(
                k in " ".join(c).lower() for k in ["title", "name", "nom"]
            ))
            title = el.get_text(strip=True) if el else ""

        desc_el  = card.find(class_=lambda c: c and any(
            k in " ".join(c).lower() for k in ["desc", "detail", "content", "text"]
        )) or card.find("p")

        price_el = card.find(class_=lambda c: c and any(
            k in " ".join(c).lower() for k in ["price", "prix", "tarif", "cost", "montant"]
        ))

        features = [
            li.get_text(strip=True)
            for li in (card.find("ul") or card).find_all("li")
            if li.get_text(strip=True)
        ] if card.find("ul") else []

        link_el = card.find("a", href=True)
        link    = link_el["href"] if link_el else ""
        if link.startswith("/"):
            link = "https://www.tunisietelecom.tn" + link

        badge_el = card.find(class_=lambda c: c and any(
            k in " ".join(c).lower() for k in ["badge", "tag", "label", "promo", "new", "nouveau"]
        ))

        return {
            "section":     section_id,
            "title":       title,
            "description": desc_el.get_text(strip=True)  if desc_el  else "",
            "price":       price_el.get_text(strip=True) if price_el else "",
            "features":    features,
            "badge":       badge_el.get_text(strip=True) if badge_el else "",
            "link":        link,
        }

    @staticmethod
    def _parse_raw(soup, section_id: str) -> list[dict]:
        links = [
            {"text": a.get_text(strip=True), "href": a["href"]}
            for a in soup.find_all("a", href=True)
            if a.get_text(strip=True)
        ]
        return [{
            "section":  section_id,
            "title":    "Extraction brute",
            "description": soup.get_text(separator=" ", strip=True)[:1000],
            "price":    "",
            "features": [],
            "badge":    "",
            "link":     "",
            "raw_links": links,
        }]

    @staticmethod
    def parse_full_page(html: str, sections: list[str] = None) -> dict:
        sections = sections or ["Mobile", "Fixe", "Internet", "Cloud"]
        result   = {}
        for section_id in sections:
            offers = TTOfferParser.parse_section(html, section_id)
            result[f"#{section_id}"] = offers
            print(f"[+] #{section_id} : {len(offers)} offres parsées")
        return result

    # ------------------------------------------------------------------
    # Nouvelles méthodes : pages détail
    # ------------------------------------------------------------------
    @staticmethod
    def parse_detail_page(html: str, url: str = "", category: str = "",
                          subcategory: str = "", sub_subcategory: str = "") -> dict:
        soup = BeautifulSoup(html, "lxml")

        # Nettoyage des éléments non essentiels
        for tag in soup.find_all(["header", "footer", "nav", "noscript", "script", "style"]):
            tag.decompose()

        # Titre de la page
        title = ""
        page_header = soup.find("div", class_=lambda c: c and "page-header" in c)
        if page_header:
            h1 = page_header.find("h1")
            title = h1.get_text(strip=True) if h1 else ""
        if not title:
            h1 = soup.find("h1")
            title = h1.get_text(strip=True) if h1 else ""

        # Slogan / sous-titre (premier paragraphe après le h1 dans page-header)
        slogan = ""
        if page_header:
            p = page_header.find("p")
            slogan = p.get_text(strip=True) if p else ""

        # Description principale (premier bloc de texte significatif)
        description = TTOfferParser._extract_description(soup)

        # Avantages
        advantages = TTOfferParser._extract_advantages(soup)

        # Forfaits / options
        plans = TTOfferParser._extract_plans(soup)

        # Options / services supplémentaires listés dans des <li>
        extra_options = TTOfferParser._extract_extra_options(soup)

        return {
            "url": url,
            "category": category,
            "subcategory": subcategory,
            "sub_subcategory": sub_subcategory,
            "title": title,
            "slogan": slogan,
            "description": description,
            "advantages": advantages,
            "plans": plans,
            "extra_options": extra_options,
        }

    @staticmethod
    def _clean_text(text: str) -> str:
        text = re.sub(r"\s+", " ", text)
        text = text.replace("\xa0", " ")
        return text.strip()

    @staticmethod
    def _extract_description(soup: BeautifulSoup) -> str:
        """Extrait le premier paragraphe de description significatif."""
        # On ignore les paragraphes dans les sections avantages/tarification
        excluded_ids = ["tarif", "avantage", "benefice", "description", "offre"]
        for p in soup.find_all("p"):
            txt = TTOfferParser._clean_text(p.get_text())
            # exclure les paragraphes vides ou trop courts
            if len(txt) < 30:
                continue
            parent = p.find_parent(id=True)
            if parent:
                pid = parent.get("id", "").lower()
                if any(k in pid for k in excluded_ids[1:]):
                    continue
            return txt
        return ""

    @staticmethod
    def _find_section_by_id(soup: BeautifulSoup, keywords: list[str]):
        """Retourne le premier élément avec un id contenant un des mots-clés."""
        for el in soup.find_all(id=True):
            eid = el.get("id", "").lower()
            for kw in keywords:
                if kw in eid:
                    return el
        return None

    @staticmethod
    def _extract_advantages(soup: BeautifulSoup) -> list[str]:
        """Extrait la liste des avantages/bénéfices de l'offre."""
        advantages = []

        section = TTOfferParser._find_section_by_id(
            soup, ["avantage", "bénéfice", "benefice", "avantages"]
        )

        if section:
            # Cas 1 : le contenu est dans le même bloc que le titre
            for p in section.find_all("p"):
                txt = TTOfferParser._clean_text(p.get_text())
                if len(txt) > 10:
                    advantages.append(txt)
            for ul in section.find_all("ul"):
                for li in ul.find_all("li"):
                    txt = TTOfferParser._clean_text(li.get_text())
                    if txt:
                        advantages.append(txt)

            # Cas 2 : le contenu se trouve dans les éléments frères suivants
            # jusqu'à la prochaine grande section
            if not advantages:
                current = section.next_sibling
                while current:
                    if getattr(current, 'name', None):
                        # arrêter si on tombe sur une autre section-titre avec id
                        if current.get("id") or (current.get("class") and "section-title" in " ".join(current.get("class", "")).lower()):
                            break
                        for p in current.find_all("p") if hasattr(current, 'find_all') else []:
                            txt = TTOfferParser._clean_text(p.get_text())
                            if len(txt) > 10:
                                advantages.append(txt)
                        for ul in (current.find_all("ul") if hasattr(current, 'find_all') else []):
                            for li in ul.find_all("li"):
                                txt = TTOfferParser._clean_text(li.get_text())
                                if txt:
                                    advantages.append(txt)
                    current = current.next_sibling

        # Fallback : chercher un titre contenant "Avantage" dans la page
        if not advantages:
            for heading in soup.find_all(["h1", "h2", "h3", "h4"]):
                txt = TTOfferParser._clean_text(heading.get_text()).lower()
                if "avantage" in txt or "bénéfice" in txt or "benefice" in txt:
                    section = heading.find_parent()
                    if section:
                        for p in section.find_all("p"):
                            adv = TTOfferParser._clean_text(p.get_text())
                            if len(adv) > 10:
                                advantages.append(adv)
                        for li in section.find_all("li"):
                            adv = TTOfferParser._clean_text(li.get_text())
                            if adv:
                                advantages.append(adv)
                    break

        seen = set()
        out = []
        for a in advantages:
            key = a.lower()
            if key not in seen:
                seen.add(key)
                out.append(a)
        return out

    @staticmethod
    def _extract_plans(soup: BeautifulSoup) -> list[dict]:
        """Extrait les cartes de forfaits/options et les tableaux de tarification."""
        plans = []

        tariff_section = TTOfferParser._find_section_by_id(
            soup, ["tarif", "forfait", "pricing"]
        )

        if not tariff_section:
            return plans

        # Collecter les racines de recherche (section + frères suivants)
        search_roots = [tariff_section]
        current = tariff_section.next_sibling
        while current:
            if getattr(current, 'name', None):
                if current.get("id"):
                    break
                search_roots.append(current)
            current = current.next_sibling

        # --- 1) Cartes de prix classiques ---
        seen_cards = set()
        for root in search_roots:
            if not hasattr(root, 'find_all'):
                continue
            for price_el in root.find_all(class_="price"):
                card = None
                for parent in price_el.parents:
                    if parent.name in ["section", "main", "body"]:
                        break
                    classes = " ".join(parent.get("class", [])).lower()
                    if "col-" in classes or "card" in classes or "pack" in classes or "tarif" in classes:
                        card = parent
                        break
                if not card:
                    card = price_el.find_parent(class_=True)

                card_id = id(card)
                if card_id in seen_cards:
                    continue
                seen_cards.add(card_id)

                price = TTOfferParser._clean_text(price_el.get_text())
                unit_el = card.find(class_="unit")
                if unit_el:
                    price += " " + TTOfferParser._clean_text(unit_el.get_text())

                details = []
                detail_container = card.find(class_=lambda c: c and "flex-column" in " ".join(c).lower())
                if detail_container:
                    for p in detail_container.find_all("p"):
                        txt = TTOfferParser._clean_text(p.get_text())
                        if txt:
                            details.append(txt)
                else:
                    for p in card.find_all("p"):
                        txt = TTOfferParser._clean_text(p.get_text())
                        if txt and txt != price:
                            details.append(txt)

                # Correction prix : si price ressemble à un volume (ex: "50 H"),
                # chercher une valeur monétaire dans les détails
                if re.search(r"\d+\s*h\b", price.lower()) or not re.search(r"dt|dinar", price.lower()):
                    money_detail = TTOfferParser._find_money_value(details)
                    if money_detail:
                        price = money_detail

                data_allowance = TTOfferParser._find_metric(details, ["go", "gb", "mo", "mb"])
                voice_allowance = TTOfferParser._find_metric(details, ["h", "heure", "mn", "min"])
                sms_allowance = TTOfferParser._find_metric(details, ["sms", "mms"])

                if price or details:
                    plans.append({
                        "price": price,
                        "details": " | ".join(details),
                        "data": data_allowance,
                        "voice": voice_allowance,
                        "sms": sms_allowance,
                        "raw_features": details,
                    })

        # --- 2) Tableaux de tarification ---
        for root in search_roots:
            if not hasattr(root, 'find_all'):
                continue
            for table in root.find_all("table"):
                table_plans = TTOfferParser._parse_tariff_table(table)
                plans.extend(table_plans)

        return plans

    @staticmethod
    def _find_money_value(details: list[str]) -> str:
        for d in details:
            if re.search(r"\d+(?:[.,]\d+)?\s*(?:dt|dinar|dt ht|dt ttc|tnd)", d.lower()):
                # Extraire la première occurrence monétaire
                m = re.search(r"(\d+(?:[.,]\d+)?\s*(?:dt|dinar|dt ht|dt ttc|tnd))", d.lower())
                if m:
                    return m.group(1).upper()
        return ""

    @staticmethod
    def _parse_tariff_table(table) -> list[dict]:
        """Parse un tableau de tarification : colonnes = forfaits, lignes = caractéristiques."""
        plans = []
        rows = table.find_all("tr")
        if len(rows) < 2:
            return plans

        # En-têtes : première ligne, ou utiliser les <th>
        header_cells = rows[0].find_all(["th", "td"])
        if len(header_cells) < 2:
            return plans

        # Nom de chaque forfait
        plan_names = [TTOfferParser._clean_text(c.get_text()) for c in header_cells[1:]]
        n_plans = len(plan_names)

        # Collecte des caractéristiques par colonne
        features_by_plan = [[] for _ in range(n_plans)]
        for row in rows[1:]:
            cells = row.find_all(["td", "th"])
            if len(cells) < 2:
                continue
            label = TTOfferParser._clean_text(cells[0].get_text())
            values = cells[1:]
            for idx in range(min(n_plans, len(values))):
                val = TTOfferParser._clean_text(values[idx].get_text())
                if val and val.lower() not in ["", "-"]:
                    features_by_plan[idx].append(f"{label}: {val}")

        for idx, name in enumerate(plan_names):
            details = features_by_plan[idx]
            if not details:
                continue
            data_allowance = TTOfferParser._find_metric(details, ["go", "gb", "mo", "mb"])
            voice_allowance = TTOfferParser._find_metric(details, ["h", "heure", "mn", "min"])
            sms_allowance = TTOfferParser._find_metric(details, ["sms", "mms"])

            plans.append({
                "price": f"Forfait {name}",
                "details": " | ".join(details),
                "data": data_allowance,
                "voice": voice_allowance,
                "sms": sms_allowance,
                "raw_features": details,
            })

        return plans

    @staticmethod
    def _find_metric(details: list[str], markers: list[str]) -> str:
        """Trouve le premier détail correspondant à un marqueur (mot entier)."""
        for d in details:
            low = d.lower()
            for m in markers:
                # "h" doit être un mot isolé (ex: "10 h"), pas "dt h t"
                if m == "h":
                    if re.search(r"\b\d+\s*h\b", low):
                        return d
                elif re.search(r"\b" + re.escape(m) + r"\b", low):
                    return d
        return ""

    @staticmethod
    def _extract_extra_options(soup: BeautifulSoup) -> list[str]:
        """Extrait les options/services additionnels listés en dehors des forfaits."""
        options = []
        for ul in soup.find_all("ul"):
            # ignorer les listes déjà dans les avantages ou tarifs ? on prend tout
            for li in ul.find_all("li"):
                txt = TTOfferParser._clean_text(li.get_text())
                if txt and len(txt) > 3:
                    options.append(txt)
        # déduplication
        seen = set()
        out = []
        for o in options:
            key = o.lower()
            if key not in seen:
                seen.add(key)
                out.append(o)
        return out
