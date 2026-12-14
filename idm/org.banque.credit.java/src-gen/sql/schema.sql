-- Script SQL généré par Acceleo (generateCredit.mtl) - schéma : Agence Centrale de Douala

CREATE TABLE CLIENT (
    id INTEGER NOT NULL,
    identifiant VARCHAR(100) NOT NULL,
    nom VARCHAR(100) NOT NULL,
    age INTEGER NOT NULL,
    revenu INTEGER NOT NULL,
    charges INTEGER NOT NULL,
    incidents INTEGER NOT NULL,
    ratioEndettement INTEGER NOT NULL,
    score INTEGER NOT NULL,
    PRIMARY KEY (id)
);

CREATE TABLE DEMANDE (
    id INTEGER NOT NULL,
    reference VARCHAR(100) NOT NULL,
    clientId INTEGER NOT NULL,
    typeCredit VARCHAR(100) NOT NULL,
    montant INTEGER NOT NULL,
    duree INTEGER NOT NULL,
    taux REAL NOT NULL,
    mensualite INTEGER NOT NULL,
    tauxEffort INTEGER NOT NULL,
    decision VARCHAR(100) NOT NULL,
    PRIMARY KEY (id),
    FOREIGN KEY (clientId) REFERENCES CLIENT (id)
);

INSERT INTO CLIENT (id, identifiant, nom, age, revenu, charges, incidents, ratioEndettement, score) VALUES (1, 'C001', 'Mballa Jean', 35, 650000, 120000, 0, 18, 82);
INSERT INTO CLIENT (id, identifiant, nom, age, revenu, charges, incidents, ratioEndettement, score) VALUES (2, 'C002', 'Nguemo Aline', 28, 420000, 150000, 1, 36, 54);
INSERT INTO CLIENT (id, identifiant, nom, age, revenu, charges, incidents, ratioEndettement, score) VALUES (3, 'C003', 'Tchoua Paul', 45, 1200000, 300000, 0, 25, 75);
INSERT INTO CLIENT (id, identifiant, nom, age, revenu, charges, incidents, ratioEndettement, score) VALUES (4, 'C004', 'Fotso Marie', 52, 300000, 180000, 3, 60, 10);
INSERT INTO CLIENT (id, identifiant, nom, age, revenu, charges, incidents, ratioEndettement, score) VALUES (5, 'C005', 'Kamga Eric', 23, 250000, 40000, 0, 16, 84);
INSERT INTO CLIENT (id, identifiant, nom, age, revenu, charges, incidents, ratioEndettement, score) VALUES (6, 'C006', 'Essomba Claire', 41, 900000, 500000, 2, 56, 24);

INSERT INTO DEMANDE (id, reference, clientId, typeCredit, montant, duree, taux, mensualite, tauxEffort, decision) VALUES (1, 'D001', 1, 'CONSOMMATION', 2000000, 24, 9.5, 91829, 33, 'ACCEPTEE');
INSERT INTO DEMANDE (id, reference, clientId, typeCredit, montant, duree, taux, mensualite, tauxEffort, decision) VALUES (2, 'D002', 1, 'AUTO', 8000000, 60, 8.0, 162211, 43, 'A_ETUDIER');
INSERT INTO DEMANDE (id, reference, clientId, typeCredit, montant, duree, taux, mensualite, tauxEffort, decision) VALUES (3, 'D003', 2, 'CONSOMMATION', 1500000, 18, 10.0, 90086, 57, 'A_ETUDIER');
INSERT INTO DEMANDE (id, reference, clientId, typeCredit, montant, duree, taux, mensualite, tauxEffort, decision) VALUES (4, 'D004', 3, 'IMMOBILIER', 45000000, 240, 6.5, 335508, 53, 'A_ETUDIER');
INSERT INTO DEMANDE (id, reference, clientId, typeCredit, montant, duree, taux, mensualite, tauxEffort, decision) VALUES (5, 'D005', 4, 'CONSOMMATION', 1000000, 12, 12.0, 88849, 90, 'REFUSEE');
INSERT INTO DEMANDE (id, reference, clientId, typeCredit, montant, duree, taux, mensualite, tauxEffort, decision) VALUES (6, 'D006', 5, 'AUTO', 3500000, 36, 7.5, 108872, 60, 'A_ETUDIER');
INSERT INTO DEMANDE (id, reference, clientId, typeCredit, montant, duree, taux, mensualite, tauxEffort, decision) VALUES (7, 'D007', 6, 'IMMOBILIER', 30000000, 180, 7.0, 269648, 86, 'REFUSEE');
INSERT INTO DEMANDE (id, reference, clientId, typeCredit, montant, duree, taux, mensualite, tauxEffort, decision) VALUES (8, 'D008', 5, 'CONSOMMATION', 500000, 10, 0.0, 50000, 36, 'ACCEPTEE');
