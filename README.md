# Système d'Aide à la Décision — Tumeurs cérébrales (IRM)

Projet de Machine Learning (ALIF83). Le sujet complet est dans `docs/sujet_projet.pdf`.

## Structure

```
data/raw/                  Dataset Kaggle "Brain Tumor MRI" (non versionné)
data/processed/            Données prétraitées
models/                    Modèles entraînés (.pt, .joblib)
notebooks/                 Notebook principal
reports/figures/           Graphiques
reports/rapports_patients/ Rapports de décision générés
src/                       Fonctions Python réutilisables
docs/                      Sujet du projet
```

## Installation

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```
