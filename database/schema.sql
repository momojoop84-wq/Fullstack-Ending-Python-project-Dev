-- ATTENTION : ce script supprime puis recrée les tables.
DROP TABLE IF EXISTS devoir, note, etudiant, matiere, classe CASCADE;

CREATE TABLE classe (
    id SERIAL PRIMARY KEY,
    nom_classe VARCHAR(10) UNIQUE NOT NULL
);

CREATE TABLE matiere (
    id SERIAL PRIMARY KEY,
    nom_matiere VARCHAR(50) UNIQUE NOT NULL
);

CREATE TABLE etudiant (
    id SERIAL PRIMARY KEY,
    numero VARCHAR(50) UNIQUE NOT NULL,
    code VARCHAR(6) NOT NULL,
    nom VARCHAR(100) NOT NULL,
    prenom VARCHAR(100) NOT NULL,
    date_naissance DATE NOT NULL,
    classe_id INTEGER NOT NULL REFERENCES classe(id),
    moyenne_generale DECIMAL(4,2) CHECK (moyenne_generale BETWEEN 0 AND 20),
    archive BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE note (
    id SERIAL PRIMARY KEY,
    etudiant_id INTEGER NOT NULL REFERENCES etudiant(id) ON DELETE CASCADE,
    matiere_id INTEGER NOT NULL REFERENCES matiere(id),
    note_examen DECIMAL(4,2) NOT NULL CHECK (note_examen BETWEEN 0 AND 20),
    moyenne DECIMAL(4,2) NOT NULL CHECK (moyenne BETWEEN 0 AND 20),
    UNIQUE (etudiant_id, matiere_id)
);

CREATE TABLE devoir (
    id SERIAL PRIMARY KEY,
    note_id INTEGER NOT NULL REFERENCES note(id) ON DELETE CASCADE,
    valeur DECIMAL(4,2) NOT NULL CHECK (valeur BETWEEN 0 AND 20)
);
