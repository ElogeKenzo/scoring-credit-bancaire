import type {
  ActionAudit,
  DecisionAnalyste,
  DecisionAuto,
  Role,
  StatutDemande,
  TypeCredit,
} from "./types";

export const ROLES: Record<Role, string> = {
  CONSEILLER: "Conseiller clientèle",
  ANALYSTE: "Analyste crédit",
  RESPONSABLE: "Responsable d'agence",
  ADMIN: "Administrateur",
  AUDITEUR: "Auditeur",
};

export const TYPES_CREDIT: Record<TypeCredit, string> = {
  CONSOMMATION: "Consommation",
  IMMOBILIER: "Immobilier",
  AUTO: "Auto",
};

export const STATUTS: Record<StatutDemande, string> = {
  BROUILLON: "Brouillon",
  SOUMISE: "Soumise",
  EVALUEE: "Évaluée",
  EN_ETUDE: "En étude",
  APPROUVEE: "Approuvée",
  REJETEE: "Rejetée",
  ANNULEE: "Annulée",
};

export const DECISIONS_AUTO: Record<DecisionAuto, string> = {
  ACCEPTEE: "Acceptée",
  A_ETUDIER: "À étudier",
  REFUSEE: "Refusée",
};

export const DECISIONS_ANALYSTE: Record<DecisionAnalyste, string> = {
  APPROUVEE: "Approuvée",
  REJETEE: "Rejetée",
  RETOURNEE: "Retournée au conseiller",
};

export const ACTIONS: Record<ActionAudit, string> = {
  LOGIN_OK: "Connexion réussie",
  LOGIN_KO: "Échec de connexion",
  COMPTE_VERROUILLE: "Compte verrouillé",
  JETON_RENOUVELE: "Session renouvelée",
  JETON_REVOQUE: "Déconnexion",
  ACCES_REFUSE: "Accès refusé",
  UTILISATEUR_CREE: "Compte créé",
  UTILISATEUR_MODIFIE: "Compte modifié",
  CLIENT_CREE: "Client créé",
  CLIENT_MODIFIE: "Client modifié",
  CLIENT_ANONYMISE: "Client anonymisé",
  DEMANDE_CREEE: "Demande créée",
  DEMANDE_MODIFIEE: "Demande modifiée",
  DEMANDE_SOUMISE: "Demande soumise",
  DECISION_MANUELLE: "Décision de l'analyste",
  DEMANDE_CONTESTEE: "Rejet contesté",
  PARAMETRES_CREES: "Paramètres créés",
  PARAMETRES_ACTIVES: "Paramètres activés",
  EXPORT_CSV: "Export CSV",
  IMPORT_IDM: "Import IDM",
};

/** Première page ouverte après la connexion, puis navigation, par rôle (matrice du CDC). */
export const NAVIGATION: Record<Role, readonly (readonly [href: string, libelle: string])[]> = {
  CONSEILLER: [
    ["/demandes", "Demandes"],
    ["/clients", "Clients"],
    ["/simulation", "Simulation"],
  ],
  ANALYSTE: [
    ["/demandes", "Demandes"],
    ["/clients", "Clients"],
  ],
  RESPONSABLE: [
    ["/tableau-de-bord", "Tableau de bord"],
    ["/demandes", "Demandes"],
    ["/clients", "Clients"],
  ],
  ADMIN: [
    ["/utilisateurs", "Utilisateurs"],
    ["/parametres", "Paramètres de scoring"],
    ["/audit", "Journal d'audit"],
  ],
  AUDITEUR: [
    ["/audit", "Journal d'audit"],
    ["/demandes", "Demandes"],
  ],
};

export const ENTITES: Record<string, string> = {
  agence: "Agence",
  utilisateur: "Utilisateur",
  client: "Client",
  demande_credit: "Demande",
  parametre_scoring: "Paramètres",
};
