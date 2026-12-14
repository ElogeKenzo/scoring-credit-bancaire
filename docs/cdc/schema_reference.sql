-- Schéma de référence - Scoring de crédit bancaire (dialecte SQLite pour le prototype).
-- En production (PostgreSQL) : INTEGER PRIMARY KEY -> GENERATED ALWAYS AS IDENTITY,
-- TEXT/JSON -> JSONB, BOOLEAN natif, horodatages TIMESTAMPTZ. Les CHECK sont identiques.
PRAGMA foreign_keys = ON;

CREATE TABLE agence (
    id      INTEGER PRIMARY KEY,
    code    TEXT NOT NULL UNIQUE,
    nom     TEXT NOT NULL,
    ville   TEXT
);

CREATE TABLE utilisateur (
    id                  INTEGER PRIMARY KEY,
    agence_id           INTEGER REFERENCES agence(id),
    email               TEXT NOT NULL UNIQUE,
    nom                 TEXT NOT NULL,
    role                TEXT NOT NULL CHECK (role IN ('CONSEILLER','ANALYSTE','RESPONSABLE','ADMIN','AUDITEUR')),
    mot_de_passe_hash   TEXT NOT NULL,
    tentatives_echec    INTEGER NOT NULL DEFAULT 0 CHECK (tentatives_echec >= 0),
    verrouille_jusqua   TEXT,
    actif               INTEGER NOT NULL DEFAULT 1 CHECK (actif IN (0,1)),
    cree_le             TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE client (
    id                  INTEGER PRIMARY KEY,
    agence_id           INTEGER NOT NULL REFERENCES agence(id),
    identifiant         TEXT NOT NULL,
    nom                 TEXT NOT NULL,
    date_naissance      TEXT NOT NULL,
    revenu_mensuel      INTEGER NOT NULL CHECK (revenu_mensuel > 0),                         -- OCL revenuPositif
    charges_mensuelles  INTEGER NOT NULL CHECK (charges_mensuelles >= 0
                                                AND charges_mensuelles < revenu_mensuel),    -- OCL chargesCoherentes
    incidents_paiement  INTEGER NOT NULL DEFAULT 0 CHECK (incidents_paiement >= 0),          -- OCL incidentsPositifs
    cree_le             TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    anonymise_le        TEXT,
    UNIQUE (agence_id, identifiant)                                                          -- OCL clientsUniques
);
CREATE INDEX ix_client_agence_nom ON client(agence_id, nom);

CREATE TABLE parametre_scoring (
    id                  INTEGER PRIMARY KEY,
    version             INTEGER NOT NULL UNIQUE,
    seuil_score_accept  INTEGER NOT NULL DEFAULT 60,
    seuil_score_etude   INTEGER NOT NULL DEFAULT 40,
    seuil_taux_effort   INTEGER NOT NULL DEFAULT 40,
    penalite_incident   INTEGER NOT NULL DEFAULT 10,
    actif               INTEGER NOT NULL DEFAULT 0 CHECK (actif IN (0,1)),
    cree_le             TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (seuil_score_accept > seuil_score_etude)
);

CREATE TABLE demande_credit (
    id           INTEGER PRIMARY KEY,
    agence_id    INTEGER NOT NULL REFERENCES agence(id),
    client_id    INTEGER NOT NULL REFERENCES client(id),
    reference    TEXT NOT NULL,
    type_credit  TEXT NOT NULL CHECK (type_credit IN ('CONSOMMATION','IMMOBILIER','AUTO')),
    montant      INTEGER NOT NULL CHECK (montant > 0),                                       -- OCL demandeValide
    duree_mois   INTEGER NOT NULL CHECK (duree_mois > 0 AND duree_mois <= 360),              -- OCL demandeValide
    taux_annuel  REAL NOT NULL CHECK (taux_annuel >= 0),                                     -- OCL demandeValide
    statut       TEXT NOT NULL DEFAULT 'BROUILLON'
                 CHECK (statut IN ('BROUILLON','SOUMISE','EVALUEE','EN_ETUDE','APPROUVEE','REJETEE','ANNULEE')),
    cree_par     INTEGER REFERENCES utilisateur(id),
    cree_le      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    soumise_le   TEXT,
    cloturee_le  TEXT,
    version      INTEGER NOT NULL DEFAULT 1,   -- verrouillage optimiste (accès concurrents)
    UNIQUE (agence_id, reference)                                                            -- OCL referencesUniques
);
CREATE INDEX ix_demande_statut ON demande_credit(agence_id, statut);
CREATE INDEX ix_demande_client ON demande_credit(client_id);

CREATE TABLE evaluation (
    id                    INTEGER PRIMARY KEY,
    demande_id            INTEGER NOT NULL REFERENCES demande_credit(id),
    parametre_id          INTEGER NOT NULL REFERENCES parametre_scoring(id),
    ratio_endettement_pct INTEGER NOT NULL CHECK (ratio_endettement_pct >= 0),
    score                 INTEGER NOT NULL CHECK (score BETWEEN 0 AND 100),
    mensualite            INTEGER NOT NULL CHECK (mensualite > 0),
    taux_effort_pct       INTEGER NOT NULL CHECK (taux_effort_pct >= 0),
    decision_auto         TEXT NOT NULL CHECK (decision_auto IN ('ACCEPTEE','A_ETUDIER','REFUSEE')),
    entrees               TEXT NOT NULL,   -- JSON : valeurs d'entrée figées (revenu, charges, incidents, montant, durée, taux)
    motifs                TEXT,
    proba_defaut          REAL CHECK (proba_defaut BETWEEN 0 AND 1),
    calcule_le            TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    calcule_par           INTEGER REFERENCES utilisateur(id)
);
CREATE INDEX ix_evaluation_demande ON evaluation(demande_id, calcule_le);
-- Historique immuable : aucune mise à jour ni suppression d'une évaluation.
CREATE TRIGGER evaluation_immuable_upd BEFORE UPDATE ON evaluation
BEGIN SELECT RAISE(ABORT, 'evaluation immuable'); END;
CREATE TRIGGER evaluation_immuable_del BEFORE DELETE ON evaluation
BEGIN SELECT RAISE(ABORT, 'evaluation immuable'); END;

CREATE TABLE decision_manuelle (
    id             INTEGER PRIMARY KEY,
    demande_id     INTEGER NOT NULL REFERENCES demande_credit(id),
    analyste_id    INTEGER NOT NULL REFERENCES utilisateur(id),
    decision       TEXT NOT NULL CHECK (decision IN ('APPROUVEE','REJETEE','RETOURNEE')),
    motif          TEXT NOT NULL CHECK (length(motif) >= 5),
    decide_le      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE historique_statut (
    id              INTEGER PRIMARY KEY,
    demande_id      INTEGER NOT NULL REFERENCES demande_credit(id),
    ancien_statut   TEXT,
    nouveau_statut  TEXT NOT NULL,
    acteur_id       INTEGER REFERENCES utilisateur(id),
    change_le       TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE journal_audit (
    id              INTEGER PRIMARY KEY,
    horodatage      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    acteur_id       INTEGER REFERENCES utilisateur(id),
    action          TEXT NOT NULL,
    entite          TEXT NOT NULL,
    entite_id       INTEGER,
    correlation_id  TEXT,
    details         TEXT            -- JSON sans donnée personnelle ni secret
);
CREATE INDEX ix_audit_date ON journal_audit(horodatage);
CREATE TRIGGER audit_immuable_upd BEFORE UPDATE ON journal_audit
BEGIN SELECT RAISE(ABORT, 'journal immuable'); END;
CREATE TRIGGER audit_immuable_del BEFORE DELETE ON journal_audit
BEGIN SELECT RAISE(ABORT, 'journal immuable'); END;
