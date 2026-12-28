from typing import Literal

from fastapi import APIRouter, HTTPException, Query

from models.schemas import (EtudiantCreate, EtudiantListResponse, EtudiantUpdate, IdsRequest,
                            RefsRequest)
from services import etudiant_service as service
from services import stats_service

router = APIRouter()


@router.get("/etudiants", response_model=EtudiantListResponse)
def lire_etudiants(
    page: int = Query(1, ge=1),
    limit: int = Query(5, ge=1, le=100),
    q: str = "",
    champ: Literal["tous", "numero", "code", "nom", "prenom"] = "tous",
    classe: str = "",
    source: Literal["", "DB", "JSON"] = "",
    validite: Literal["tous", "valide", "invalide"] = "valide",
    vue: Literal["actifs", "archives"] = "actifs",
):
    return service.lister(page, limit, q, champ, classe, source, validite, vue)


@router.post("/etudiants", status_code=201)
def ajouter_etudiant(etudiant: EtudiantCreate):
    try:
        return {"id": service.ajouter(etudiant)}
    except service.Doublon:
        raise HTTPException(409, "Ce numéro existe déjà en base")


@router.patch("/etudiants/{etudiant_id}")
def modifier_etudiant(etudiant_id: int, modification: EtudiantUpdate):
    try:
        service.modifier(etudiant_id, modification)
    except service.Introuvable:
        raise HTTPException(404, "Étudiant introuvable ou archivé")
    except service.Doublon:
        raise HTTPException(409, "Ce numéro existe déjà en base")
    return {"message": "Modification enregistrée"}


@router.post("/etudiants/importer")
def importer_etudiants(demande: RefsRequest):
    return service.importer(demande.refs)


@router.post("/etudiants/archiver")
def archiver(demande: IdsRequest):
    return {"nombre": service.changer_archive(demande.ids, True)}


@router.post("/etudiants/restaurer")
def restaurer(demande: IdsRequest):
    return {"nombre": service.changer_archive(demande.ids, False)}


@router.get("/classes")
def classes():
    return service.lister_classes()


@router.get("/stats")
def stats():
    return stats_service.calculer()
