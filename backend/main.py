import logging
from pathlib import Path

import psycopg2
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from api.etudiants import router

app = FastAPI(title="API DevData Projet", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.include_router(router, tags=["Etudiants"])


@app.exception_handler(psycopg2.Error)
@app.exception_handler(RuntimeError)
def erreur_base(request: Request, erreur: Exception):
    logging.error("Erreur base de données : %s", erreur)
    return JSONResponse({"detail": "Base de données indisponible ou mal configurée"}, 500)


@app.get("/")
def racine():
    return RedirectResponse("/app/html/index.html")


@app.get("/health")
def health():
    return {"status": "OK"}


app.mount("/app", StaticFiles(directory=Path(__file__).resolve().parent.parent / "frontend"))
