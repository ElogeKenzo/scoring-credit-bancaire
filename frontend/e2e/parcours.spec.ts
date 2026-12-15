import { readFile } from "node:fs/promises";

import { expect, test, type Page } from "@playwright/test";

import { connecter, MOT_DE_PASSE, saisirDemande, unique } from "./outils";

// Toute erreur de script ou violation de la politique de contenu fait échouer le test.
const erreurs: string[] = [];
test.beforeEach(({ page }) => {
  erreurs.length = 0;
  page.on("pageerror", (error) => erreurs.push(error.message));
  page.on("console", (message) => {
    if (/Content.Security.Policy/i.test(message.text())) erreurs.push(message.text());
  });
});
test.afterEach(() => expect(erreurs).toEqual([]));

const D002 = { client: "C002", montant: "1 500 000", duree: "36", taux: "11" };
const D005 = { client: "C004", montant: "1 000 000", duree: "12", taux: "12" };

async function soumettre(page: Page, demande: Parameters<typeof saisirDemande>[1]) {
  await saisirDemande(page, demande);
  await page.getByRole("button", { name: "Soumettre et évaluer" }).click();
  await expect(page.getByRole("heading", { name: "Résultat d'évaluation" })).toBeVisible();
}

test("CR-01 : identifiants refusés, puis session conservée et déconnexion", async ({ page }) => {
  await page.goto("/demandes");
  await expect(page).toHaveURL(/connexion/);
  await page.getByRole("button", { name: "Se connecter" }).click();
  await expect(page.getByText("Ce champ est obligatoire.")).toHaveCount(2);
  await page.getByLabel("Adresse e-mail").fill("inconnu@example.com");
  await page.getByLabel("Mot de passe").fill(MOT_DE_PASSE);
  await page.getByRole("button", { name: "Se connecter" }).click();
  await expect(page.getByText("E-mail ou mot de passe incorrect.")).toBeVisible();

  await connecter(page, "conseiller");
  await page.reload();
  await expect(page.getByRole("heading", { name: "Demandes" })).toBeVisible();
  // Jeton d'accès expiré : renouvellement transparent.
  await page.context().clearCookies({ name: "access_token" });
  await page.getByRole("link", { name: "Clients" }).click();
  await expect(page.getByRole("cell", { name: "C001" })).toBeVisible();
  await page.getByRole("button", { name: "Se déconnecter" }).click();
  await expect(page).toHaveURL(/connexion/);
  await page.goto("/clients");
  await expect(page).toHaveURL(/connexion/);
});

test("CR-03 : création, modification et recherche d'un client", async ({ page }) => {
  const identifiant = unique("C");
  await connecter(page, "conseiller");
  await page.getByRole("link", { name: "Clients" }).click();
  await page.getByRole("button", { name: "Nouveau client" }).click();
  const fiche = page.getByRole("dialog");
  await fiche.getByLabel("Identifiant").fill(identifiant);
  await fiche.getByLabel("Nom complet").fill("Essai Fictif");
  await fiche.getByLabel("Date de naissance").fill(`${new Date().getFullYear() - 17}-01-01`);
  await fiche.getByLabel("Revenu mensuel (XAF)").fill("300 000");
  await fiche.getByLabel("Charges mensuelles (XAF)").fill("300 000");
  await fiche.getByRole("button", { name: "Créer le client" }).click();
  await expect(fiche.getByText("Le client doit avoir entre 18 et 75 ans.")).toBeVisible();

  await fiche.getByLabel("Date de naissance").fill("1990-05-17");
  await fiche.getByRole("button", { name: "Créer le client" }).click();
  await expect(fiche.getByText(/inférieures au revenu/)).toBeVisible();
  await fiche.getByLabel("Charges mensuelles (XAF)").fill("50000");
  await fiche.getByRole("button", { name: "Créer le client" }).click();
  await expect(page.getByText(`Client ${identifiant} enregistré.`)).toBeVisible();

  await page.getByLabel("Nom ou identifiant du client").fill(identifiant);
  await page.getByRole("button", { name: "Rechercher" }).click();
  await expect(page.getByRole("cell", { name: /17\/05\/1990/ })).toBeVisible();
  await page.getByRole("button", { name: "Modifier Essai Fictif" }).click();
  await fiche.getByLabel("Revenu mensuel (XAF)").fill("450000");
  await fiche.getByRole("button", { name: "Enregistrer les modifications" }).click();
  await expect(page.getByRole("cell", { name: /^450\s000\sXAF$/ })).toBeVisible();

  await connecter(page, "responsable");
  await page.getByRole("link", { name: "Clients" }).click();
  await page.getByLabel("Nom ou identifiant du client").fill(identifiant);
  await page.getByRole("button", { name: "Rechercher" }).click();
  await page.getByRole("button", { name: "Anonymiser Essai Fictif" }).click();
  await page.getByRole("button", { name: "Anonymiser définitivement" }).click();
  await expect(page.getByText("Client anonymisé.", { exact: true })).toBeVisible();
  await expect(page.getByText("Aucun client ne correspond à cette recherche.")).toBeVisible();
});

test("CR-04 et CR-05 : saisie refusée, brouillon, puis résultat de D001", async ({ page }) => {
  const reference = unique("D");
  await connecter(page, "conseiller");
  await saisirDemande(page, {
    client: "C001",
    reference,
    montant: "2 000 000",
    duree: "999",
    taux: "9,5",
  });
  await page.getByRole("button", { name: "Enregistrer en brouillon" }).click();
  await expect(page.getByText("La durée doit être comprise entre 1 et 360 mois.")).toBeVisible();
  await page.getByLabel("Durée (mois)").fill("24");
  await page.getByRole("button", { name: "Enregistrer en brouillon" }).click();
  await expect(page.getByText("Brouillon").first()).toBeVisible();
  await page.getByRole("link", { name: "Modifier" }).click();
  await expect(page.getByLabel("Référence")).toHaveValue(reference);
  await page.getByRole("button", { name: "Soumettre et évaluer" }).click();

  const resultat = page.locator("section", { hasText: "Résultat d'évaluation" });
  await expect(resultat).toContainText(/82\s*\/ 100/);
  await expect(resultat).toContainText(/91\s829\sXAF/);
  await expect(resultat).toContainText(/33\s%/);
  await expect(resultat).toContainText("Acceptée");
  await expect(page.getByText("Approuvée").first()).toBeVisible();

  await saisirDemande(page, {
    client: "C001",
    reference,
    montant: "1",
    duree: "1",
    taux: "0",
  });
  await page.getByRole("button", { name: "Enregistrer en brouillon" }).click();
  await expect(
    page
      .locator("form")
      .getByText(/référence/i)
      .last(),
  ).toBeVisible();
  await expect(page).toHaveURL(/nouvelle/);
});

test("CR-08 : l'analyste approuve un dossier en étude", async ({ page }) => {
  const reference = unique("D");
  await connecter(page, "conseiller");
  await soumettre(page, { ...D002, reference });
  await expect(page.getByText("En étude").first()).toBeVisible();
  await expect(page.getByRole("heading", { name: "Rendre une décision" })).toHaveCount(0);

  await connecter(page, "analyste");
  await page.getByLabel("Statut").selectOption("EN_ETUDE");
  await page.getByRole("link", { name: reference }).click();
  await page.getByRole("button", { name: "Approuver" }).click();
  await expect(page.getByText("Le motif doit contenir au moins 5 caractères.")).toBeVisible();
  await page.getByLabel("Motif de la décision").fill("Garanties vérifiées");
  await page.getByRole("button", { name: "Approuver" }).click();
  await expect(page.getByText("Décision enregistrée.")).toBeVisible();
  await expect(page.getByText("Garanties vérifiées")).toBeVisible();
  await expect(page.getByRole("button", { name: "Rejeter" })).toHaveCount(0);
});

test("CR-09 : un rejet se conteste une seule fois", async ({ page }) => {
  const reference = unique("D");
  await connecter(page, "conseiller");
  await soumettre(page, { ...D005, reference });
  await expect(page.getByText("Rejetée").first()).toBeVisible();
  const adresse = page.url();
  await page.getByLabel("Motif de la contestation").fill("Revenu complémentaire omis");
  await page.getByRole("button", { name: "Contester le rejet" }).click();
  await expect(page.getByText("Contestation enregistrée.")).toBeVisible();
  await expect(page.getByText("En étude").first()).toBeVisible();

  await connecter(page, "analyste");
  await page.goto(adresse);
  await page.getByLabel("Motif de la décision").fill("Capacité insuffisante");
  await page.getByRole("button", { name: "Rejeter" }).click();
  await expect(page.getByText("Décision enregistrée.")).toBeVisible();

  await connecter(page, "conseiller");
  await page.goto(adresse);
  await expect(page.getByText("Capacité insuffisante")).toBeVisible();
  await expect(page.getByRole("button", { name: "Contester le rejet" })).toHaveCount(0);
});

test("CR-10 : la simulation donne le résultat de D001 sans rien créer", async ({ page }) => {
  await connecter(page, "conseiller");
  const total = page.getByText(/résultats?, page/);
  const avant = await total.textContent();
  await page.getByRole("link", { name: "Simulation" }).click();
  await page.getByLabel("Revenu mensuel (XAF)").fill("650000");
  await page.getByLabel("Charges mensuelles (XAF)").fill("120000");
  await page.getByLabel("Montant (XAF)").fill("2000000");
  await page.getByLabel("Durée (mois)").fill("24");
  await page.getByLabel("Taux annuel (%)").fill("9.5");
  await page.getByRole("button", { name: "Simuler" }).click();
  const resultat = page.locator("section", { hasText: "Résultat de la simulation" });
  await expect(resultat).toContainText(/82\s*\/ 100/);
  await expect(resultat).toContainText(/91\s829\sXAF/);
  await page.getByRole("link", { name: "Demandes" }).click();
  await expect(total).toHaveText(avant!);
});

test("CR-12 : une nouvelle version de paramètres s'active", async ({ page }) => {
  await connecter(page, "admin");
  await page.getByRole("link", { name: "Paramètres de scoring" }).click();
  await page.getByRole("button", { name: "Nouvelle version" }).click();
  const boite = page.getByRole("dialog");
  await boite.getByLabel("Score minimal pour accepter").fill("40");
  await boite.getByRole("button", { name: "Créer la version" }).click();
  await expect(boite.getByText(/supérieur au seuil d'étude/)).toBeVisible();
  await boite.getByLabel("Score minimal pour accepter").fill("70");
  await boite.getByRole("button", { name: "Créer la version" }).click();
  const avis = page.getByText(/^Version \d+ créée/);
  await expect(avis).toBeVisible();
  const version = /\d+/.exec((await avis.textContent())!)![0];
  for (const cible of [version, "1"]) {
    await page.getByRole("button", { name: `Activer la version ${cible}`, exact: true }).click();
    await boite.getByRole("button", { name: "Activer la version" }).click();
    await expect(page.getByText(`Version ${cible} activée.`)).toBeVisible();
  }
});

test("CR-13 : tableau de bord et export CSV concordent", async ({ page }) => {
  await connecter(page, "conseiller");
  await soumettre(page, { ...D005, reference: unique("D") });
  await connecter(page, "responsable");
  const tuile = page.locator("dl div", { hasText: "Demandes" }).first();
  const total = Number((await tuile.locator("dd").textContent())!.replace(/\D/g, ""));
  await page.getByRole("link", { name: "Demandes", exact: true }).click();
  const attente = page.waitForEvent("download");
  await page.getByRole("button", { name: "Exporter en CSV" }).click();
  const contenu = await readFile(await (await attente).path(), "utf8");
  expect(contenu.startsWith("\ufeffreference;")).toBe(true);
  expect(contenu.trim().split("\n")).toHaveLength(total + 1);
});

test("F-03 et F-14 : compte créé puis désactivé, actions journalisées", async ({ page }) => {
  const nom = unique("Compte ");
  await connecter(page, "admin");
  await page.getByRole("button", { name: "Nouveau compte" }).click();
  const boite = page.getByRole("dialog");
  await boite.getByLabel("Nom complet").fill(nom);
  await boite.getByLabel("Adresse e-mail").fill(`${unique("u")}@example.com`);
  await boite.getByLabel("Mot de passe initial").fill(MOT_DE_PASSE);
  await boite.getByRole("button", { name: "Créer le compte" }).click();
  await expect(boite.getByText("L'agence est obligatoire pour ce rôle.")).toBeVisible();
  await boite.getByLabel("Code de l'agence").fill("AG001");
  await boite.getByRole("button", { name: "Créer le compte" }).click();
  await expect(page.getByText(`Compte de ${nom} créé.`)).toBeVisible();
  await page.getByRole("button", { name: `Désactiver le compte de ${nom}` }).click();
  await expect(page.getByText(`Compte de ${nom} désactivé.`)).toBeVisible();

  await connecter(page, "auditeur");
  await page.getByLabel("Action", { exact: true }).selectOption("UTILISATEUR_MODIFIE");
  await expect(page.getByRole("cell", { name: "Compte modifié" }).first()).toBeVisible();
  await expect(page.getByRole("table")).not.toContainText(nom);
});
