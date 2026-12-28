"""Modèles Pydantic et règles de validation."""
import re
from datetime import date, datetime
from typing import Annotated, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

Note = Annotated[float, Field(ge=0, le=20)]


class Matiere(BaseModel):
    devoirs: List[Note] = Field(..., min_length=1)
    examen: Note

    @property
    def moyenne(self) -> float:
        devoirs = sum(self.devoirs) / len(self.devoirs)
        return round((devoirs + 2 * self.examen) / 3, 2)


def moyenne_generale(matieres: Dict[str, Matiere]) -> Optional[float]:
    if not matieres:
        return None
    return round(sum(m.moyenne for m in matieres.values()) / len(matieres), 2)


class Regles(BaseModel):
    """Validations partagées par l'ajout et la modification."""
    model_config = ConfigDict(str_strip_whitespace=True)

    @field_validator("numero", check_fields=False)
    @classmethod
    def valider_numero(cls, v):
        if v is None or not v.isalnum() or len(v) > 50:
            raise ValueError("numéro : lettres et chiffres uniquement")
        return v

    @field_validator("code", check_fields=False)
    @classmethod
    def valider_code(cls, v):
        if v is None or not re.fullmatch(r"[A-Z]{3}[0-9]{3}", v):
            raise ValueError("code : 3 majuscules puis 3 chiffres")
        return v

    @field_validator("nom", check_fields=False)
    @classmethod
    def valider_nom(cls, v):
        if v is None or len(v) < 2 or len(v) > 100 or not v[0].isalpha():
            raise ValueError("nom : au moins 2 caractères, commençant par une lettre")
        return v

    @field_validator("prenom", check_fields=False)
    @classmethod
    def valider_prenom(cls, v):
        if v is None or len(v) < 3 or len(v) > 100 or not v[0].isalpha():
            raise ValueError("prénom : au moins 3 caractères, commençant par une lettre")
        return v

    @field_validator("classe", check_fields=False)
    @classmethod
    def valider_classe(cls, v):
        v = (v or "").upper().replace(" ", "")
        if not re.fullmatch(r"[3-6][A-D]", v):
            raise ValueError("classe : de 3A à 6D")
        return v

    @field_validator("date_naissance", mode="before", check_fields=False)
    @classmethod
    def valider_date(cls, v):
        if isinstance(v, str):
            for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
                try:
                    v = datetime.strptime(v.strip(), fmt).date()
                    break
                except ValueError:
                    pass
        if not isinstance(v, date) or not date(1900, 1, 1) <= v <= date.today():
            raise ValueError("date : JJ/MM/AAAA, entre 1900 et aujourd'hui")
        return v

    @field_validator("matieres", check_fields=False)
    @classmethod
    def valider_matieres(cls, v):
        if not v or any(not nom.strip() or len(nom) > 50 for nom in v):
            raise ValueError("matières : au moins une, avec un nom de 50 caractères maximum")
        return v


class EtudiantCreate(Regles):
    numero: str
    code: str
    nom: str
    prenom: str
    date_naissance: date
    classe: str
    matieres: Dict[str, Matiere]


class EtudiantUpdate(Regles):
    """Modification partielle : seuls les champs envoyés sont changés."""
    numero: Optional[str] = None
    code: Optional[str] = None
    nom: Optional[str] = None
    prenom: Optional[str] = None
    date_naissance: Optional[date] = None
    classe: Optional[str] = None
    matieres: Optional[Dict[str, Matiere]] = None


class EtudiantResponse(BaseModel):
    """Ligne affichée. Les champs restent souples pour montrer les invalides."""
    id: Optional[int] = None      # identifiant PostgreSQL
    ref: Optional[int] = None     # position dans le fichier JSON
    source: str
    valide: bool = True
    archive: bool = False
    numero: str = ""
    code: str = ""
    nom: str = ""
    prenom: str = ""
    date_naissance: str = ""
    classe: str = ""
    matieres: Dict[str, dict] = Field(default_factory=dict)
    moyenne_generale: Optional[float] = None
    erreurs: List[str] = Field(default_factory=list)


class EtudiantListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    data: List[EtudiantResponse]


class RefsRequest(BaseModel):
    refs: List[int] = Field(..., min_length=1)


class IdsRequest(BaseModel):
    ids: List[int] = Field(..., min_length=1)
