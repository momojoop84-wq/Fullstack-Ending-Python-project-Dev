"""Lecture seule de valides.json et invalides.json."""
import json
import re
from pathlib import Path

from pydantic import ValidationError

from models.schemas import EtudiantCreate, Matiere, moyenne_generale

DATA = Path(__file__).resolve().parent.parent / "data"


def _lire(nom):
    chemin = DATA / nom
    if not chemin.exists():
        return []
    with chemin.open(encoding="utf-8") as fichier:
        return json.load(fichier)


def charger_valides():
    lignes = []
    for ref, item in enumerate(_lire("valides.json")):
        matieres = {n: Matiere(**m) for n, m in item.get("matieres", {}).items()}
        lignes.append({
            "ref": ref, "source": "JSON", "valide": True,
            **{c: str(item.get(c, "")) for c in
               ("numero", "code", "nom", "prenom", "date_naissance", "classe")},
            "matieres": {n: {**m.model_dump(), "moyenne": m.moyenne} for n, m in matieres.items()},
            "moyenne_generale": moyenne_generale(matieres),
        })
    return lignes


def _lire_notes(texte):
    """Convertit « Math[14|12:15] #... » ; les matières illisibles sont ignorées."""
    matieres = {}
    for nom, devoirs, examen in re.findall(r"([^#\[\]]+)\[([^\]:]*):([^\]]*)\]", texte):
        try:
            matieres[nom.strip()] = {
                "devoirs": [float(d.replace(",", ".")) for d in devoirs.split("|")],
                "examen": float(examen.replace(",", ".")),
            }
        except ValueError:
            pass
    return matieres


def charger_invalides():
    lignes = []
    for ref, item in enumerate(_lire("invalides.json")):
        ligne = {
            "numero": item.get("Numero") or item.get("numero") or "",
            "code": item.get("CODE") or "",
            "nom": item.get("Nom") or "",
            "prenom": item.get("Prénom") or "",
            "date_naissance": item.get("Date de naissance") or "",
            "classe": item.get("Classe") or "",
        }
        notes = _lire_notes(item.get("Note") or "")
        try:
            EtudiantCreate(**ligne, matieres=notes)
            erreurs = ["à vérifier"]
        except ValidationError as e:
            erreurs = sorted({str(err["loc"][0]) for err in e.errors()})
        # Seules les matières correctes sont proposées à la correction
        correctes = {}
        for nom, valeurs in notes.items():
            try:
                Matiere(**valeurs)
                correctes[nom] = valeurs
            except ValidationError:
                pass
        lignes.append({**ligne, "ref": ref, "source": "JSON", "valide": False,
                       "matieres": correctes, "erreurs": erreurs})
    return lignes
