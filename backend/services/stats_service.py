"""Indicateurs du dashboard : base PostgreSQL complétée par les fichiers JSON."""
from collections import defaultdict

from core.database import transaction
from services.etudiant_service import numeros_en_base
from services.json_service import charger_invalides, charger_valides


def calculer():
    with transaction() as cursor:
        cursor.execute("""
            SELECT archive, COUNT(*) FROM etudiant GROUP BY archive
        """)
        compte = dict(cursor.fetchall())
        cursor.execute("""
            SELECT c.nom_classe, COUNT(*), COUNT(e.moyenne_generale),
                   COALESCE(SUM(e.moyenne_generale), 0)
            FROM etudiant e JOIN classe c ON c.id = e.classe_id
            WHERE e.archive = FALSE
            GROUP BY c.nom_classe
        """)
        classes_db = cursor.fetchall()
        cursor.execute("""
            SELECT e.numero, e.nom, e.prenom, c.nom_classe, e.moyenne_generale
            FROM etudiant e JOIN classe c ON c.id = e.classe_id
            WHERE e.archive = FALSE AND e.moyenne_generale IS NOT NULL
            ORDER BY e.moyenne_generale DESC
            LIMIT 10
        """)
        top = [{"numero": r[0], "nom": r[1], "prenom": r[2], "classe": r[3],
                "moyenne": float(r[4]), "source": "DB"} for r in cursor.fetchall()]
        deja = numeros_en_base(cursor)

    valides = [l for l in charger_valides() if l["numero"] not in deja]
    invalides = [l for l in charger_invalides() if l["numero"] not in deja]

    effectifs, notes, somme = defaultdict(int), defaultdict(int), defaultdict(float)
    for classe, effectif, nb_notes, total in classes_db:
        effectifs[classe] += effectif
        notes[classe] += nb_notes
        somme[classe] += float(total)
    for l in valides:
        effectifs[l["classe"]] += 1
        if l["moyenne_generale"] is not None:
            notes[l["classe"]] += 1
            somme[l["classe"]] += l["moyenne_generale"]
            top.append({**{c: l[c] for c in ("numero", "nom", "prenom", "classe")},
                        "moyenne": l["moyenne_generale"], "source": "JSON"})

    total_db = compte.get(False, 0)
    total_valides = total_db + len(valides)
    return {
        "total": total_valides + len(invalides),
        "total_db": total_db,
        "total_json": len(valides) + len(invalides),
        "total_valides": total_valides,
        "total_invalides": len(invalides),
        "total_archives": compte.get(True, 0),
        "par_classe": [{"classe": c, "effectif": effectifs[c]} for c in sorted(effectifs)],
        "moyenne_par_classe": [{"classe": c, "moyenne": round(somme[c] / notes[c], 2)}
                               for c in sorted(notes) if notes[c]],
        "top10": sorted(top, key=lambda e: -e["moyenne"])[:10],
    }
