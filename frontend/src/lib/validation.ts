/** Validation côté client, identique aux règles OCL appliquées par l'API (domain/regles.py). */
import { z } from "zod";

// Pas de code généré à la volée : la politique de sécurité du contenu interdit eval.
z.config({ jitless: true });

const ENTIER_MAX = 2_147_483_647;
const AGE_MIN = 18;
const AGE_MAX = 75;
const DUREE_MAX_MOIS = 360;

const obligatoire = "Ce champ est obligatoire.";
const texte = (max: number) =>
  z.string().trim().min(1, obligatoire).max(max, `${max} caractères au maximum.`);

/** Accepte les espaces de milliers et la virgule décimale. */
const compact = (value: string) => value.replace(/\s/g, "").replace(",", ".");

const entier = (valid: (n: number) => boolean, message: string) =>
  z
    .string()
    .transform(compact)
    .pipe(
      z
        .string()
        .min(1, obligatoire)
        .regex(/^-?\d+$/, "Saisissez un nombre entier.")
        .transform(Number)
        .refine((n) => Math.abs(n) <= ENTIER_MAX, "Ce nombre est trop grand.")
        .refine(valid, message),
    );

const decimal = (message: string) =>
  z
    .string()
    .transform(compact)
    .pipe(
      z
        .string()
        .min(1, obligatoire)
        .regex(/^-?\d+(\.\d+)?$/, "Saisissez un nombre.")
        .transform(Number)
        .refine((n) => n >= 0, message),
    );

export function ageEn(naissance: string, aujourdhui: string): number {
  const [a, b] = [naissance, aujourdhui].map((d) => d.split("-").map(Number)) as [
    [number, number, number],
    [number, number, number],
  ];
  const avant = b[1] < a[1] || (b[1] === a[1] && b[2] < a[2]);
  return b[0] - a[0] - Number(avant);
}

/** Date du jour au Cameroun, au format AAAA-MM-JJ. */
export const aujourdhui = () =>
  new Intl.DateTimeFormat("en-CA", { timeZone: "Africa/Douala" }).format(new Date());

const finances = {
  revenu_mensuel: entier((n) => n > 0, "Le revenu mensuel doit être strictement positif."),
  charges_mensuelles: entier((n) => n >= 0, "Les charges doivent être positives ou nulles."),
  incidents_paiement: entier((n) => n >= 0, "Le nombre d'incidents doit être positif ou nul."),
};
const credit = {
  montant: entier((n) => n > 0, "Le montant doit être strictement positif."),
  duree_mois: entier(
    (n) => n >= 1 && n <= DUREE_MAX_MOIS,
    `La durée doit être comprise entre 1 et ${DUREE_MAX_MOIS} mois.`,
  ),
  taux_annuel: decimal("Le taux annuel doit être positif ou nul."),
};

const chargesCoherentes = {
  check: (v: { charges_mensuelles: number; revenu_mensuel: number }) =>
    // Forme négative : une saisie non numérique a déjà son propre message.
    !(v.charges_mensuelles >= v.revenu_mensuel),
  options: {
    path: ["charges_mensuelles"],
    message: "Les charges doivent être inférieures au revenu mensuel.",
  },
};

export const connexionSchema = z.object({
  email: z.string().trim().min(1, obligatoire).pipe(z.email("Adresse e-mail invalide.")),
  mot_de_passe: z.string().min(1, obligatoire).max(128, "128 caractères au maximum."),
});

export const clientSchema = z
  .object({
    identifiant: texte(20),
    nom: texte(120),
    date_naissance: z
      .string()
      .min(1, obligatoire)
      .refine((date) => {
        const age = ageEn(date, aujourdhui());
        return age >= AGE_MIN && age <= AGE_MAX;
      }, `Le client doit avoir entre ${AGE_MIN} et ${AGE_MAX} ans.`),
    ...finances,
  })
  .refine(chargesCoherentes.check, chargesCoherentes.options);

export const demandeSchema = z.object({
  client_id: z
    .number()
    .optional()
    .pipe(z.number({ error: "Choisissez un client." })),
  reference: texte(20),
  type_credit: z.enum(["CONSOMMATION", "IMMOBILIER", "AUTO"]),
  ...credit,
});

export const simulationSchema = z
  .object({ ...finances, ...credit })
  .refine(chargesCoherentes.check, chargesCoherentes.options);

export const motifSchema = z.object({
  motif: z
    .string()
    .trim()
    .min(5, "Le motif doit contenir au moins 5 caractères.")
    .max(1000, "1 000 caractères au maximum."),
});

const seuil = entier((n) => n >= 0 && n <= 100, "Saisissez une valeur entre 0 et 100.");
export const parametreSchema = z
  .object({
    seuil_score_accept: seuil,
    seuil_score_etude: seuil,
    seuil_taux_effort: seuil,
    penalite_incident: seuil,
  })
  .refine((v) => v.seuil_score_accept > v.seuil_score_etude, {
    path: ["seuil_score_accept"],
    message: "Le seuil d'acceptation doit être supérieur au seuil d'étude.",
  });

const motDePasse = z
  .string()
  .min(12, "12 caractères au minimum.")
  .max(128, "128 caractères au maximum.");
export const motDePasseSchema = z.object({ mot_de_passe: motDePasse });

export const utilisateurSchema = z
  .object({
    email: connexionSchema.shape.email,
    nom: texte(120),
    role: z.enum(["CONSEILLER", "ANALYSTE", "RESPONSABLE", "ADMIN", "AUDITEUR"]),
    agence_code: z.string().trim().max(20, "20 caractères au maximum."),
    mot_de_passe: motDePasse,
  })
  .refine((v) => v.agence_code !== "" || v.role === "ADMIN" || v.role === "AUDITEUR", {
    path: ["agence_code"],
    message: "L'agence est obligatoire pour ce rôle.",
  });
