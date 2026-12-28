# DevData : gestion des étudiants

FastAPI, PostgreSQL (SQL écrit à la main), HTML/CSS/JavaScript et Chart.js.

Application web de gestion des notes d'étudiants, qui réutilise les données du projet Python.

- Liste paginée combinant PostgreSQL et JSON
- Recherche, filtres, ajout, modification, importation et archivage
- Tableau de bord avec indicateurs et graphiques

## Aperçu

![Registre des étudiants](docs/registre.png)

![Tableau de bord](docs/dashboard.png)

## Installation (Linux)

Prérequis : Python 3.10+, `python3-venv`, PostgreSQL.

```bash
sudo -u postgres psql -c "CREATE USER devdata WITH PASSWORD 'changez_moi';"
sudo -u postgres createdb -O devdata devdata
./scripts/setup.sh      # au premier lancement, crée backend/.env : ajustez-le et relancez
./scripts/start.sh
```

- Application : http://127.0.0.1:8000
- Documentation de l'API : http://127.0.0.1:8000/docs
- Sauvegarde : `./scripts/backup.sh`

## Règles

- PostgreSQL est la source principale. La liste affiche les lignes DB, puis les lignes JSON.
- Un numéro présent en base (même archivé) masque les lignes JSON de même numéro.
- Seules les lignes DB actives sont modifiables.
- Moyenne d'une matière : (moyenne des devoirs + 2 × examen) / 3.
  Moyenne générale : moyenne des matières.
- Une ligne invalide se corrige avec « Corriger » : elle est enregistrée en base,
  le fichier JSON n'est jamais modifié.
- Dashboard : total = actifs en base + valides JSON + invalides JSON. Les archivés sont comptés à part.

## API

| Méthode | Chemin | Rôle |
|---|---|---|
| GET | /etudiants | page, limit, q, champ, classe, source, validite, vue |
| POST | /etudiants | ajouter |
| PATCH | /etudiants/{id} | modifier |
| POST | /etudiants/importer | `{"refs": [..]}` (lignes JSON) |
| POST | /etudiants/archiver, /etudiants/restaurer | `{"ids": [..]}` |
| GET | /classes, /stats | listes et indicateurs |

## Attention

Ne relancez pas `backend/data/export_json.py` : il produit un format sans le détail des notes,
différent du `valides.json` actuel.
