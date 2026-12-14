import { afterEach, describe, expect, it, vi } from "vitest";

import { api, ApiError, query, renewSession } from "@/lib/api";
import { applyApiError } from "@/lib/forms";
import { formatDate, formatDuree, formatInstant, formatJour, formatXaf } from "@/lib/format";
import {
  ageEn,
  clientSchema,
  demandeSchema,
  simulationSchema,
  utilisateurSchema,
} from "@/lib/validation";
import { simulerApi, utilisateur } from "./outils";

describe("formats français (NF-12)", () => {
  it("sépare les milliers et suit l'unité", () => {
    expect(formatXaf(2_000_000)).toBe("2\u00a0000\u00a0000\u00a0XAF");
    expect(formatXaf(0)).toBe("0\u00a0XAF");
  });
  it("affiche les dates en jj/mm/aaaa, à l'heure du Cameroun", () => {
    expect(formatDate("1991-03-09")).toBe("09/03/1991");
    expect(formatJour("2026-12-14T23:30:00Z")).toBe("15/12/2026");
    expect(formatInstant("2026-12-14T23:30:00Z")).toBe("15/12/2026 00:30");
  });
  it.each([
    [20, "moins d'une minute"],
    [300, "5 min"],
    [7200, "2 h"],
    [7500, "2 h 5 min"],
    [172800, "2 j"],
    [180000, "2 j 2 h"],
  ])("exprime une durée de %i s", (secondes, texte) => {
    expect(formatDuree(secondes)).toBe(texte);
  });
});

const erreurs = (schema: typeof clientSchema | typeof demandeSchema, valeur: object) => [
  ...new Set(schema.safeParse(valeur).error?.issues.map((i) => i.path[0])),
];

describe("validation identique aux règles OCL", () => {
  const fiche = {
    identifiant: "C001",
    nom: "Mballa Jean",
    date_naissance: "1991-03-09",
    revenu_mensuel: "650 000",
    charges_mensuelles: "120000",
    incidents_paiement: "0",
  };
  const credit = {
    client_id: 1,
    reference: "D001",
    type_credit: "AUTO",
    montant: "2 000 000",
    duree_mois: "24",
    taux_annuel: "9,5",
  };

  it("convertit les saisies françaises en nombres", () => {
    expect(clientSchema.parse(fiche).revenu_mensuel).toBe(650000);
    expect(demandeSchema.parse(credit)).toMatchObject({ montant: 2000000, taux_annuel: 9.5 });
  });
  it.each([
    ["revenu_mensuel", "abc"],
    ["charges_mensuelles", "650000"],
    ["charges_mensuelles", "-1"],
    ["incidents_paiement", "-1"],
    ["date_naissance", ""],
    ["date_naissance", "1900-01-01"],
    ["nom", "   "],
  ])("refuse %s = %j", (champ, valeur) => {
    expect(erreurs(clientSchema, { ...fiche, [champ]: valeur })).toEqual([champ]);
  });
  it.each([
    ["client_id", undefined],
    ["montant", "0"],
    ["montant", "3000000000"],
    ["montant", "12,5"],
    ["duree_mois", "0"],
    ["duree_mois", "361"],
    ["taux_annuel", "-1"],
    ["taux_annuel", "abc"],
    ["reference", "x".repeat(21)],
  ])("refuse %s = %j", (champ, valeur) => {
    expect(erreurs(demandeSchema, { ...credit, [champ]: valeur })).toEqual([champ]);
  });
  it("accepte un taux nul et les bornes de durée", () => {
    for (const duree_mois of ["1", "360"]) {
      expect(erreurs(demandeSchema, { ...credit, duree_mois, taux_annuel: "0" })).toEqual([]);
    }
  });
  it("signale chaque règle non respectée, comme l'API", () => {
    expect(erreurs(clientSchema, { ...fiche, revenu_mensuel: "0" })).toEqual([
      "revenu_mensuel",
      "charges_mensuelles",
    ]);
  });
  it("calcule l'âge au jour près", () => {
    expect(ageEn("2008-12-15", "2026-12-14")).toBe(17);
    expect(ageEn("2008-12-14", "2026-12-14")).toBe(18);
  });
  it("applique la cohérence des charges à la simulation", () => {
    const valeur = { ...fiche, ...credit, charges_mensuelles: "700000" };
    expect(simulationSchema.safeParse(valeur).success).toBe(false);
  });
  it("exige une agence sauf pour l'administrateur et l'auditeur", () => {
    const compte = {
      email: "a@example.com",
      nom: "A",
      agence_code: "",
      mot_de_passe: "x".repeat(12),
    };
    expect(utilisateurSchema.safeParse({ ...compte, role: "ANALYSTE" }).success).toBe(false);
    expect(utilisateurSchema.safeParse({ ...compte, role: "AUDITEUR" }).success).toBe(true);
  });
});

describe("client de l'API", () => {
  afterEach(() => {
    document.cookie = "csrf_token=; max-age=0";
  });

  it("envoie le jeton CSRF avec les écritures seulement", async () => {
    document.cookie = "csrf_token=abc";
    const appels = simulerApi({ "GET /x": { body: 1 }, "POST /x": { status: 204 } });
    await api("/x");
    await api("/x", { method: "POST", body: { a: 1 } });
    expect(appels.map((a) => a.headers.get("X-CSRF-Token"))).toEqual([null, "abc"]);
  });
  it("renouvelle la session une seule fois pour des appels simultanés", async () => {
    let ouverte = false;
    const appels = simulerApi({
      "GET /x": () => (ouverte ? { body: "ok" } : { status: 401, body: { message: "Expirée" } }),
      "POST /auth/refresh": () => {
        ouverte = true;
        return { body: utilisateur("ANALYSTE") };
      },
    });
    expect(await Promise.all([api("/x"), api("/x")])).toEqual(["ok", "ok"]);
    expect(appels.filter((a) => a.cle === "POST /auth/refresh")).toHaveLength(1);
  });
  it("rend un message lisible si la réponse n'est pas du JSON ou si le réseau tombe", async () => {
    vi.stubGlobal("fetch", async () => new Response("<html>", { status: 502 }));
    await expect(api("/x")).rejects.toMatchObject({ status: 502, message: /ne répond pas/ });
    vi.stubGlobal("fetch", async () => {
      throw new TypeError("réseau");
    });
    await expect(renewSession()).rejects.toMatchObject({ status: 0, message: /injoignable/ });
  });
  it("omet les filtres vides", () => {
    expect(query({ q: "", page: 2, statut: undefined, nom: "é&" })).toBe("?page=2&nom=%C3%A9%26");
    expect(query({})).toBe("");
  });
});

describe("erreurs de formulaire", () => {
  it("place les règles sous leur champ et garde le reste", () => {
    const setError = vi.fn();
    const connue = { champ: "montant", message: "Trop petit" };
    expect(applyApiError(new ApiError(422, "Refus", [connue]), ["montant"], setError)).toBeNull();
    expect(setError).toHaveBeenCalledWith("montant", { message: "Trop petit" }, expect.anything());
    const mixte = new ApiError(422, "Refus", [connue, { champ: "autre", message: "?" }]);
    expect(applyApiError(mixte, ["montant"], setError)).toBe(mixte);
    expect(applyApiError("texte", [], setError)).toBeNull();
  });
});
