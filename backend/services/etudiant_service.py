"""Accès PostgreSQL (SQL écrit à la main) et fusion avec les fichiers JSON."""
from psycopg2 import errors
from pydantic import ValidationError

from core.database import transaction
from models.schemas import EtudiantCreate, EtudiantUpdate, moyenne_generale
from services.json_service import charger_invalides, charger_valides

CHAMPS_RECHERCHE = ("numero", "code", "nom", "prenom")


class Doublon(Exception):
    pass


class Introuvable(Exception):
    pass


# ---------- Lecture ----------

def _filtre_sql(q, champ, classe, archive):
    conditions, params = ["e.archive = %s"], [archive]
    if q:
        motif = "%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        # Les noms de colonnes viennent d'une liste fixe, jamais de l'utilisateur
        colonnes = [champ] if champ in CHAMPS_RECHERCHE else CHAMPS_RECHERCHE
        conditions.append("(" + " OR ".join(f"e.{c} ILIKE %s" for c in colonnes) + ")")
        params += [motif] * len(colonnes)
    if classe:
        conditions.append("c.nom_classe = %s")
        params.append(classe)
    return " AND ".join(conditions), params


def _correspond(ligne, q, champ, classe):
    if classe and ligne["classe"] != classe:
        return False
    colonnes = [champ] if champ in CHAMPS_RECHERCHE else CHAMPS_RECHERCHE
    return not q or any(q.lower() in ligne[c].lower() for c in colonnes)


def _ajouter_matieres(cursor, etudiants):
    if not etudiants:
        return
    par_id = {e["id"]: e for e in etudiants}
    cursor.execute("""
        SELECT n.etudiant_id, m.nom_matiere, n.note_examen, n.moyenne,
               ARRAY_AGG(d.valeur ORDER BY d.id)
        FROM note n
        JOIN matiere m ON m.id = n.matiere_id
        JOIN devoir d ON d.note_id = n.id
        WHERE n.etudiant_id = ANY(%s)
        GROUP BY n.id, m.nom_matiere
        ORDER BY n.id
    """, (list(par_id),))
    for etudiant_id, matiere, examen, moyenne, devoirs in cursor.fetchall():
        par_id[etudiant_id]["matieres"][matiere] = {
            "devoirs": [float(d) for d in devoirs],
            "examen": float(examen),
            "moyenne": float(moyenne),
        }


def numeros_en_base(cursor):
    """Tous les numéros, archivés compris : ils masquent les lignes JSON."""
    cursor.execute("SELECT numero FROM etudiant")
    return {row[0] for row in cursor.fetchall()}


def lister(page=1, limit=5, q="", champ="tous", classe="", source="", validite="valide",
           vue="actifs"):
    q = q.strip()
    offset = (page - 1) * limit
    archive = vue == "archives"
    total_db, data = 0, []

    with transaction() as cursor:
        # La base ne contient que des données valides
        if source != "JSON" and validite != "invalide":
            where, params = _filtre_sql(q, champ, classe, archive)
            jointure = f"FROM etudiant e JOIN classe c ON c.id = e.classe_id WHERE {where}"
            cursor.execute(f"SELECT COUNT(*) {jointure}", params)
            total_db = cursor.fetchone()[0]
            cursor.execute(f"""
                SELECT e.id, e.numero, e.code, e.nom, e.prenom, e.date_naissance,
                       c.nom_classe, e.moyenne_generale, e.archive
                {jointure}
                ORDER BY e.id
                LIMIT %s OFFSET %s
            """, params + [limit, offset])
            for r in cursor.fetchall():
                data.append({
                    "id": r[0], "source": "DB", "numero": r[1], "code": r[2], "nom": r[3],
                    "prenom": r[4], "date_naissance": r[5].strftime("%d/%m/%Y"),
                    "classe": r[6],
                    "moyenne_generale": None if r[7] is None else float(r[7]),
                    "archive": r[8], "matieres": {},
                })
            _ajouter_matieres(cursor, data)
        deja_en_base = numeros_en_base(cursor)

    json_filtre = []
    if source != "DB" and not archive:
        lignes = []
        if validite != "invalide":
            lignes += charger_valides()
        if validite != "valide":
            lignes += charger_invalides()
        json_filtre = [l for l in lignes
                       if l["numero"] not in deja_en_base and _correspond(l, q, champ, classe)]

    # La liste est « toutes les lignes DB, puis toutes les lignes JSON »
    offset_json = max(0, offset - total_db)
    data += json_filtre[offset_json:offset_json + limit - len(data)]

    return {"total": total_db + len(json_filtre), "page": page, "page_size": limit, "data": data}


def lister_classes():
    with transaction() as cursor:
        cursor.execute("SELECT nom_classe FROM classe")
        classes = {row[0] for row in cursor.fetchall()}
    return sorted(classes | {l["classe"] for l in charger_valides()})


# ---------- Écriture ----------

def _id_classe(cursor, nom):
    cursor.execute("""
        INSERT INTO classe (nom_classe) VALUES (%s)
        ON CONFLICT (nom_classe) DO UPDATE SET nom_classe = EXCLUDED.nom_classe
        RETURNING id
    """, (nom,))
    return cursor.fetchone()[0]


def _enregistrer_notes(cursor, etudiant_id, matieres):
    cursor.execute("DELETE FROM note WHERE etudiant_id = %s", (etudiant_id,))
    for nom, matiere in matieres.items():
        cursor.execute("""
            INSERT INTO matiere (nom_matiere) VALUES (%s)
            ON CONFLICT (nom_matiere) DO UPDATE SET nom_matiere = EXCLUDED.nom_matiere
            RETURNING id
        """, (nom.strip(),))
        matiere_id = cursor.fetchone()[0]
        cursor.execute("""
            INSERT INTO note (etudiant_id, matiere_id, note_examen, moyenne)
            VALUES (%s, %s, %s, %s) RETURNING id
        """, (etudiant_id, matiere_id, matiere.examen, matiere.moyenne))
        note_id = cursor.fetchone()[0]
        for valeur in matiere.devoirs:
            cursor.execute("INSERT INTO devoir (note_id, valeur) VALUES (%s, %s)",
                           (note_id, valeur))


def _inserer(cursor, e: EtudiantCreate):
    """Retourne l'id créé, ou None si le numéro existe déjà."""
    cursor.execute("""
        INSERT INTO etudiant (numero, code, nom, prenom, date_naissance, classe_id,
                              moyenne_generale)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (numero) DO NOTHING
        RETURNING id
    """, (e.numero, e.code, e.nom, e.prenom, e.date_naissance,
          _id_classe(cursor, e.classe), moyenne_generale(e.matieres)))
    row = cursor.fetchone()
    if row is None:
        return None
    _enregistrer_notes(cursor, row[0], e.matieres)
    return row[0]


def ajouter(etudiant: EtudiantCreate):
    with transaction() as cursor:
        nouvel_id = _inserer(cursor, etudiant)
        if nouvel_id is None:
            raise Doublon(etudiant.numero)
    return nouvel_id


def importer(refs):
    par_ref = {l["ref"]: l for l in charger_valides()}
    bilan = {"importes": 0, "doublons": 0, "erreurs": 0}
    with transaction() as cursor:
        for ref in refs:
            ligne = par_ref.get(ref)
            try:
                etudiant = EtudiantCreate(**{
                    champ: ligne[champ] for champ in EtudiantCreate.model_fields
                }) if ligne else None
            except ValidationError:
                etudiant = None
            if etudiant is None:
                bilan["erreurs"] += 1
            elif _inserer(cursor, etudiant) is None:
                bilan["doublons"] += 1
            else:
                bilan["importes"] += 1
    return bilan


def modifier(etudiant_id, modification: EtudiantUpdate):
    champs = modification.model_dump(exclude_unset=True)
    try:
        with transaction() as cursor:
            cursor.execute("SELECT id FROM etudiant WHERE id = %s AND archive = FALSE FOR UPDATE",
                           (etudiant_id,))
            if cursor.fetchone() is None:
                raise Introuvable(etudiant_id)
            if "matieres" in champs:
                champs.pop("matieres")
                _enregistrer_notes(cursor, etudiant_id, modification.matieres)
                champs["moyenne_generale"] = moyenne_generale(modification.matieres)
            if "classe" in champs:
                champs["classe_id"] = _id_classe(cursor, champs.pop("classe"))
            if champs:
                # Les clés sont les champs déclarés dans EtudiantUpdate
                affectations = ", ".join(f"{c} = %s" for c in champs)
                cursor.execute(f"UPDATE etudiant SET {affectations} WHERE id = %s",
                               [*champs.values(), etudiant_id])
    except errors.UniqueViolation:
        raise Doublon(modification.numero)


def changer_archive(ids, archive):
    with transaction() as cursor:
        cursor.execute("UPDATE etudiant SET archive = %s WHERE id = ANY(%s) AND archive <> %s",
                       (archive, ids, archive))
        return cursor.rowcount
