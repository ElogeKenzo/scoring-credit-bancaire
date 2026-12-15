import { AxeBuilder } from "@axe-core/playwright";
import { expect, type Page } from "@playwright/test";

import donnees from "./comptes.json" with { type: "json" };

export type Role = "conseiller" | "analyste" | "responsable" | "admin" | "auditeur";
export const MOT_DE_PASSE = donnees.mot_de_passe;

/** Suffixe unique : les navigateurs partagent la même base. */
export const unique = (prefixe: string) =>
  `${prefixe}${Date.now().toString(36)}${Math.floor(Math.random() * 1000)}`.toUpperCase();

export async function connecter(page: Page, role: Role) {
  await page.context().clearCookies();
  await page.goto("/connexion");
  await page.getByLabel("Adresse e-mail").fill(`${role}@example.com`);
  await page.getByLabel("Mot de passe").fill(MOT_DE_PASSE);
  await page.getByRole("button", { name: "Se connecter" }).click();
  await expect(page.getByRole("navigation", { name: "Navigation principale" })).toBeVisible();
}

/** Aucune violation WCAG 2.1 A ou AA. Le CDC n'exige que le niveau critique (3.9). */
export async function verifierAccessibilite(page: Page) {
  const { violations } = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  expect(
    violations.map((v) => `${v.id} (${v.impact}) : ${v.nodes.map((n) => n.target).join(", ")}`),
  ).toEqual([]);
}

/** Remplit une nouvelle demande pour un client du jeu de référence. */
export async function saisirDemande(
  page: Page,
  demande: { client: string; reference: string; montant: string; duree: string; taux: string },
) {
  await page.goto("/demandes/nouvelle");
  await page.getByRole("button", { name: "Choisir un client" }).click();
  const choix = page.getByRole("dialog");
  await choix.getByLabel("Nom ou identifiant du client").fill(demande.client);
  await choix.getByRole("button", { name: "Rechercher" }).click();
  await choix.getByRole("listitem").getByRole("button", { name: demande.client }).click();
  await page.getByLabel("Référence").fill(demande.reference);
  await page.getByLabel("Montant (XAF)").fill(demande.montant);
  await page.getByLabel("Durée (mois)").fill(demande.duree);
  await page.getByLabel("Taux annuel (%)").fill(demande.taux);
}
