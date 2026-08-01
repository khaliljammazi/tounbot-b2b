import json
import base64
from pathlib import Path

import pandas as pd


class DashboardGenerator:
    """Génère un dashboard HTML statique à partir des données ETL."""

    def __init__(self, output_dir: str = "tt_output"):
        self.output_dir = Path(output_dir)
        self.processed_dir = self.output_dir / "processed"

    def _load_data(self) -> tuple[pd.DataFrame, pd.DataFrame]:
        offers = pd.read_csv(self.processed_dir / "tt_offers.csv", encoding="utf-8-sig")
        plans = pd.read_csv(self.processed_dir / "tt_plans.csv", encoding="utf-8-sig")
        offers = offers.fillna("")
        plans = plans.fillna("")
        return offers, plans

    def _build_summary(self, offers: pd.DataFrame, plans: pd.DataFrame) -> dict:
        total_offers = len(offers)
        total_plans = len(plans)
        priced_plans = plans[plans["has_plan"] == True]
        cat_counts = offers.groupby("category").size().to_dict()
        subcat_counts = offers.groupby(["category", "subcategory"]).size().to_dict()
        avg_price = priced_plans["price_value"].mean() if not priced_plans.empty else 0
        return {
            "total_offers": total_offers,
            "total_plans": total_plans,
            "priced_plans": len(priced_plans),
            "avg_price": round(float(avg_price), 2) if avg_price else 0,
            "category_counts": cat_counts,
            "subcategory_counts": {f"{k[0]} - {k[1]}": v for k, v in subcat_counts.items()},
        }

    def _to_json_records(self, df: pd.DataFrame) -> list[dict]:
        records = df.to_dict(orient="records")
        # Convertir les types non sérialisables
        for rec in records:
            for k, v in rec.items():
                if pd.isna(v):
                    rec[k] = None
                elif isinstance(v, (int, float)):
                    rec[k] = v
                else:
                    rec[k] = str(v)
        return records

    def generate(self, output_path: str = "dashboard.html") -> Path:
        offers, plans = self._load_data()
        summary = self._build_summary(offers, plans)

        offers_json = json.dumps(self._to_json_records(offers), ensure_ascii=False)
        plans_json = json.dumps(self._to_json_records(plans), ensure_ascii=False)
        summary_json = json.dumps(summary, ensure_ascii=False)

        html = self._render(summary_json, offers_json, plans_json)
        path = Path(output_path)
        path.write_text(html, encoding="utf-8")
        print(f"[+] Dashboard généré : {path}")
        return path

    def _render(self, summary_json: str, offers_json: str, plans_json: str) -> str:
        return f"""<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Dashboard - Offres Tunisie Telecom Entreprise</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css" rel="stylesheet">
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
    <style>
        body {{ background-color: #f8f9fa; }}
        .card-stat {{ border-left: 5px solid #0d6efd; }}
        .section-title {{ margin-top: 2rem; margin-bottom: 1rem; }}
        .table-container {{ max-height: 500px; overflow-y: auto; }}
    </style>
</head>
<body>
    <div class="container-fluid p-4">
    <div class="header-dashboard d-flex gap-3">
    <img class="logo-tt mr-2" src="https://www.tunisietelecom.tn/assets/svg/logo.svg" alt="Tunisie Telecom Logo" style="height: 50px; margin-bottom: 20px;">
    
        <h1 class="mb-4">Offres Tunisie Telecom Entreprise</h1>
</div>
        <div class="row g-4 mb-4">
            <div class="col-md-3">
                <div class="card card-stat shadow-sm h-100">
                    <div class="card-body">
                        <h5 class="card-title text-muted">Offres</h5>
                        <p class="card-text display-6" id="total-offers">-</p>
                    </div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="card card-stat shadow-sm h-100" style="border-left-color: #198754;">
                    <div class="card-body">
                        <h5 class="card-title text-muted">Forfaits / Options</h5>
                        <p class="card-text display-6" id="total-plans">-</p>
                    </div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="card card-stat shadow-sm h-100" style="border-left-color: #dc3545;">
                    <div class="card-body">
                        <h5 class="card-title text-muted">Forfaits tarifés</h5>
                        <p class="card-text display-6" id="priced-plans">-</p>
                    </div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="card card-stat shadow-sm h-100" style="border-left-color: #fd7e14;">
                    <div class="card-body">
                        <h5 class="card-title text-muted">Prix moyen (DT HT)</h5>
                        <p class="card-text display-6" id="avg-price">-</p>
                    </div>
                </div>
            </div>
        </div>

        <div class="row g-4 mb-4">
            <div class="col-md-6">
                <div class="card shadow-sm">
                    <div class="card-header fw-bold">Répartition par catégorie</div>
                    <div class="card-body"><canvas id="catChart"></canvas></div>
                </div>
            </div>
            <div class="col-md-6">
                <div class="card shadow-sm">
                    <div class="card-header fw-bold">Distribution des prix (DT HT)</div>
                    <div class="card-body"><canvas id="priceChart"></canvas></div>
                </div>
            </div>
        </div>

        <h2 class="section-title">🔍 Offres</h2>
        <div class="mb-3 row">
            <div class="col-md-4">
                <input type="text" id="offerSearch" class="form-control" placeholder="Rechercher une offre...">
            </div>
            <div class="col-md-3">
                <select id="categoryFilter" class="form-select"><option value="">Toutes les catégories</option></select>
            </div>
        </div>
        <div class="table-container">
            <table class="table table-striped table-hover" id="offersTable">
                <thead class="table-dark"><tr>
                    <th>Catégorie</th><th>Sous-catégorie</th><th>Offre</th>
                    <th>Description</th><th>Avantages</th><th>URL</th>
                </tr></thead>
                <tbody></tbody>
            </table>
        </div>

        <h2 class="section-title">💶 Forfaits & Options</h2>
        <div class="mb-3 row">
            <div class="col-md-4">
                <input type="text" id="planSearch" class="form-control" placeholder="Rechercher un forfait...">
            </div>
        </div>
        <div class="table-container">
            <table class="table table-striped table-hover" id="plansTable">
                <thead class="table-dark"><tr>
                    <th>Offre</th><th>Catégorie</th><th>Prix</th>
                    <th>Voix</th><th>Data</th><th>SMS</th><th>Détails</th>
                </tr></thead>
                <tbody></tbody>
            </table>
        </div>
    </div>

    <script>
        const summary = {summary_json};
        const offers = {offers_json};
        const plans = {plans_json};

        document.getElementById('total-offers').textContent = summary.total_offers;
        document.getElementById('total-plans').textContent = summary.total_plans;
        document.getElementById('priced-plans').textContent = summary.priced_plans;
        document.getElementById('avg-price').textContent = summary.avg_price;

        // Catégories
        const catLabels = Object.keys(summary.category_counts);
        const catData = Object.values(summary.category_counts);
        new Chart(document.getElementById('catChart'), {{
            type: 'doughnut',
            data: {{
                labels: catLabels,
                datasets: [{{
                    data: catData,
                    backgroundColor: ['#0d6efd', '#198754', '#dc3545', '#fd7e14', '#6f42c1']
                }}]
            }}
        }});

        // Prix
        const pricedPlans = plans.filter(p => p.price_value);
        const priceBuckets = {{}};
        pricedPlans.forEach(p => {{
            const val = parseFloat(p.price_value);
            const bucket = Math.floor(val / 20) * 20;
            const label = `${{bucket}}-${{bucket+20}} DT`;
            priceBuckets[label] = (priceBuckets[label] || 0) + 1;
        }});
        new Chart(document.getElementById('priceChart'), {{
            type: 'bar',
            data: {{
                labels: Object.keys(priceBuckets),
                datasets: [{{
                    label: 'Nombre de forfaits',
                    data: Object.values(priceBuckets),
                    backgroundColor: '#0d6efd'
                }}]
            }},
            options: {{ scales: {{ y: {{ beginAtZero: true }} }} }}
        }});

        // Remplir filtres
        const catFilter = document.getElementById('categoryFilter');
        catLabels.forEach(c => {{
            const opt = document.createElement('option');
            opt.value = c; opt.textContent = c;
            catFilter.appendChild(opt);
        }});

        function renderOffers(filterText = '', category = '') {{
            const tbody = document.querySelector('#offersTable tbody');
            tbody.innerHTML = '';
            offers.filter(o => {{
                const text = (o.title + ' ' + o.description + ' ' + o.advantages).toLowerCase();
                return text.includes(filterText.toLowerCase()) && (!category || o.category === category);
            }}).forEach(o => {{
                const tr = document.createElement('tr');
                tr.innerHTML = `
                    <td>${{o.category}}</td>
                    <td>${{o.subcategory}}</td>
                    <td><strong>${{o.title}}</strong></td>
                    <td>${{o.description.substring(0, 150)}}${{o.description.length > 150 ? '...' : ''}}</td>
                    <td>${{o.advantages.substring(0, 200)}}${{o.advantages.length > 200 ? '...' : ''}}</td>
                    <td><a href="${{o.url}}" target="_blank">Voir</a></td>
                `;
                tbody.appendChild(tr);
            }});
        }}

        function renderPlans(filterText = '') {{
            const tbody = document.querySelector('#plansTable tbody');
            tbody.innerHTML = '';
            plans.filter(p => {{
                const text = (p.offer_title + ' ' + p.details + ' ' + p.price).toLowerCase();
                return text.includes(filterText.toLowerCase());
            }}).forEach(p => {{
                const tr = document.createElement('tr');
                tr.innerHTML = `
                    <td>${{p.offer_title}}</td>
                    <td>${{p.category}}</td>
                    <td>${{p.price}}</td>
                    <td>${{p.voice}}</td>
                    <td>${{p.data}}</td>
                    <td>${{p.sms}}</td>
                    <td>${{p.details}}</td>
                `;
                tbody.appendChild(tr);
            }});
        }}

        document.getElementById('offerSearch').addEventListener('input', e => renderOffers(e.target.value, catFilter.value));
        catFilter.addEventListener('change', e => renderOffers(document.getElementById('offerSearch').value, e.target.value));
        document.getElementById('planSearch').addEventListener('input', e => renderPlans(e.target.value));

        renderOffers();
        renderPlans();
    </script>
</body>
</html>"""
