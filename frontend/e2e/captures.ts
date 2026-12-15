import { expect, test } from "@playwright/test";

import { connecter, saisirDemande } from "./outils";

const DOSSIER = "../docs/captures";
test.use({ viewport: { width: 1200, height: 800 } });

test("captures du guide utilisateur", async ({ page }) => {
  test.setTimeout(180_000);
  const capture = (nom: string) =>
    page.screenshot({ path: `${DOSSIER}/${nom}.png`, fullPage: true, animations: "disabled" });

  await page.goto("/");
  await capture("accueil");
  await page.goto("/connexion");
  await capture("connexion");

  await connecter(page, "conseiller");
  for (const reference of ["D002", "D003", "D004", "D005", "D006", "D007", "D008", "D001"]) {
    await page.goto("/demandes");
    await page.getByRole("link", { name: reference, exact: true }).click();
    await page.getByRole("button", { name: "Soumettre et évaluer" }).click();
    await expect(page.getByRole("heading", { name: "Résultat d'évaluation" })).toBeVisible();
  }
  await capture("resultat");
  await page.goto("/demandes");
  await expect(page.getByRole("link", { name: "D005" })).toBeVisible();
  await capture("demandes");
  await page.getByRole("link", { name: "D005" }).click();
  await expect(page.getByRole("heading", { name: "Contester le rejet" })).toBeVisible();
  await capture("contestation");
  await page.goto("/clients");
  await expect(page.getByRole("cell", { name: "C001" })).toBeVisible();
  await capture("clients");
  await saisirDemande(page, {
    client: "C001",
    reference: "D009",
    montant: "2 000 000",
    duree: "24",
    taux: "9,5",
  });
  await capture("nouvelle-demande");

  await connecter(page, "analyste");
  await page.getByRole("link", { name: "D002" }).click();
  await expect(page.getByRole("heading", { name: "Rendre une décision" })).toBeVisible();
  await capture("decision");

  await connecter(page, "responsable");
  await expect(page.getByRole("heading", { name: "Décisions automatiques" })).toBeVisible();
  await page.waitForTimeout(500);
  await capture("tableau-de-bord");

  await connecter(page, "admin");
  await expect(page.getByRole("cell", { name: "Aude Contrôle", exact: true })).toBeVisible();
  await capture("utilisateurs");
  await page.goto("/parametres");
  await expect(page.getByText("Active", { exact: true })).toBeVisible();
  await capture("parametres");
  await page.goto("/audit");
  await expect(page.getByRole("table")).toBeVisible();
  await capture("audit");

  await page.setViewportSize({ width: 390, height: 800 });
  await connecter(page, "conseiller");
  await page.getByRole("link", { name: "D001" }).click();
  await expect(page.getByRole("heading", { name: "Résultat d'évaluation" })).toBeVisible();
  await capture("mobile");
});
