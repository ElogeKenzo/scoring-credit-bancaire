import { expect, test, type Page } from "@playwright/test";

import { connecter, saisirDemande, unique, verifierAccessibilite, type Role } from "./outils";

const ECRANS: Record<Role, string[]> = {
  conseiller: ["/demandes", "/demandes/nouvelle", "/clients", "/simulation"],
  analyste: ["/demandes"],
  responsable: ["/tableau-de-bord", "/clients"],
  admin: ["/parametres", "/utilisateurs", "/audit"],
  auditeur: ["/audit"],
};

async function sansDebordement(page: Page, adresse: string) {
  const debordement = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );
  expect(debordement, adresse).toBe(0);
}

/** Thème clair par défaut, puis sombre, sur la page ouverte. */
async function verifierDeuxThemes(page: Page) {
  await verifierAccessibilite(page);
  await page.getByRole("button", { name: "Changer de thème" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await verifierAccessibilite(page);
  await page.getByRole("button", { name: "Changer de thème" }).click();
}

test("accueil, connexion et page introuvable accessibles", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  for (const adresse of ["/", "/connexion"]) {
    await page.goto(adresse);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    await verifierDeuxThemes(page);
    await sansDebordement(page, adresse);
  }
  await page.goto("/adresse-inconnue");
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await verifierAccessibilite(page);
});

test("le thème choisi est rendu par le serveur", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Changer de thème" }).click();
  const reponse = await page.reload();
  expect(await reponse?.text()).toContain('data-theme="dark"');
});

test("l'animation de l'accueil s'arrête à la demande", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Arrêter l'animation" }).click();
  await expect(page.locator(".orbit-tour")).toHaveCSS("animation-play-state", "paused");
  await page.emulateMedia({ reducedMotion: "reduce" });
  await expect(page.locator(".orbit-tour")).toHaveCSS("animation-name", "none");
});

for (const [role, adresses] of Object.entries(ECRANS) as [Role, string[]][]) {
  test(`écrans accessibles et sans débordement : ${role}`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await connecter(page, role);
    for (const adresse of adresses) {
      await page.goto(adresse);
      await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
      await expect(page.getByText("Chargement…")).toHaveCount(0);
      await verifierDeuxThemes(page);
      await sansDebordement(page, adresse);
    }
  });
}

test("fiche et boîte de dialogue accessibles, saisie possible au clavier", async ({ page }) => {
  await connecter(page, "conseiller");
  await page.goto("/clients");
  await page.getByRole("button", { name: "Nouveau client" }).press("Enter");
  await page.getByRole("button", { name: "Créer le client" }).press("Enter");
  await expect(page.getByText("Ce champ est obligatoire.").first()).toBeVisible();
  await expect(page.getByRole("dialog").getByLabel("Identifiant")).toBeFocused();
  await verifierAccessibilite(page);
  await page.keyboard.press("Escape");
  await expect(page.getByRole("button", { name: "Nouveau client" })).toBeFocused();

  const demande = { client: "C004", montant: "1000000", duree: "12", taux: "12" };
  await saisirDemande(page, { ...demande, reference: unique("D") });
  await page.getByLabel("Taux annuel (%)").press("Enter");
  await expect(page.getByRole("heading", { name: "Contester le rejet" })).toBeVisible();
  await verifierAccessibilite(page);
});
