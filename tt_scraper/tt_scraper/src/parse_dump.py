from bs4 import BeautifulSoup # type: ignore
import json

soup = BeautifulSoup(open("tt_page_dump.html", encoding="utf-8"), "lxml")

# ------------------------------------------------------------------ #
# DEBUG 1 — Tous les IDs disponibles
# ------------------------------------------------------------------ #
print("=== IDs disponibles ===")
ids = [el.get("id") for el in soup.find_all(id=True) if el.get("id")]
for i in ids:
    print(f"  #{i}")

# ------------------------------------------------------------------ #
# DEBUG 2 — Tous les liens de la page
# ------------------------------------------------------------------ #
print("\n=== Liens trouvés ===")
links = soup.find_all("a", href=True)
for a in links[:20]:
    print(f"  {a['href'][:80]} → {a.get_text(strip=True)[:50]}")

# ------------------------------------------------------------------ #
# DEBUG 3 — Structure par section (équivalent de ton info_div LinkedIn)
# ------------------------------------------------------------------ #
SECTIONS = ["Mobile", "Fixe", "Internet", "Cloud"]

for section_id in SECTIONS:
    print(f"\n=== SECTION #{section_id} ===")
    section = soup.find(id=section_id)

    if not section:
        print(f"  [!] Section introuvable")
        continue

    print(f"  Tag : <{section.name}> class='{section.get('class')}'")

    # Enfants directs (équivalent de tes child[i] LinkedIn)
    children = [c for c in section.children if getattr(c, "name", None)]
    print(f"  Enfants directs : {len(children)}")
    for i, ch in enumerate(children[:5]):
        print(f"    child[{i}] <{ch.name}> class='{ch.get('class')}' text='{ch.get_text(strip=True)[:60]}'")

    # Cartes d'offres
    cards = section.find_all(
        lambda tag: tag.name in ["article", "div", "li"] and
        any(k in " ".join(tag.get("class", [])).lower()
            for k in ["offer", "card", "pack", "tarif", "product", "solution"])
    )
    print(f"  Cartes trouvées : {len(cards)}")
    for card in cards[:3]:
        print(f"\n  === OFFRE ===")
        title_el = card.find(["h2", "h3", "h4", "h5"])
        print(f"    Titre : {title_el.get_text(strip=True) if title_el else 'N/A'}")
        price_el = card.find(class_=lambda c: c and any(
            k in " ".join(c).lower() for k in ["price", "prix", "tarif", "cost"]
        ))
        print(f"    Prix  : {price_el.get_text(strip=True) if price_el else 'N/A'}")
        features = [li.get_text(strip=True) for li in card.find_all("li")]
        print(f"    Features : {features[:3]}")
        link_el = card.find("a", href=True)
        print(f"    Lien  : {link_el['href'] if link_el else 'N/A'}")