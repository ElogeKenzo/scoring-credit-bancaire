import type { components } from "./api-types";

type Schemas = components["schemas"];

export type Utilisateur = Schemas["UtilisateurOut"];
export type Role = Schemas["Role"];
export type Client = Schemas["ClientOut"];
export type Demande = Schemas["DemandeOut"];
export type DemandeDetail = Schemas["DemandeDetail"];
export type Evaluation = Schemas["EvaluationOut"];
export type EvaluationHistorique = Schemas["EvaluationHistorique"];
export type DecisionAuto = Schemas["DecisionAuto"];
export type DecisionAnalyste = Schemas["DecisionAnalyste"];
export type StatutDemande = Schemas["StatutDemande"];
export type TypeCredit = Demande["type_credit"];
export type Parametre = Schemas["ParametreOut"];
export type TableauDeBord = Schemas["TableauDeBord"];
export type Audit = Schemas["AuditOut"];
export type ActionAudit = Schemas["Action"];
export type Page<T> = { elements: T[]; page: number; size: number; total: number };
