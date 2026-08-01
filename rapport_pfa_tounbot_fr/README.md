# Rapport PFA TounBot

Rapport LaTeX français autonome inspiré de la structure académique du rapport
de référence, mais entièrement rédigé pour TounBot.

## Compilation

XeLaTeX et Times New Roman sont requis.

```powershell
cd rapport_pfa_tounbot_fr
xelatex -interaction=nonstopmode -halt-on-error main.tex
xelatex -interaction=nonstopmode -halt-on-error main.tex
xelatex -interaction=nonstopmode -halt-on-error main.tex
```

## Diagrammes

Les sources PlantUML sont dans `diagrams/`. Pour les régénérer :

```powershell
java -jar tools/plantuml.jar -tpng -o rendered diagrams/*.puml
```

## Captures

Placer les captures réelles dans `assets/screenshots/` avec les noms indiqués
par les cadres du rapport. La page de garde provisoire est isolée dans
`frontmatter/page_garde_provisoire.tex`.
