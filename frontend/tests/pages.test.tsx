import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import AppLayout from "@/app/(app)/layout";
import AuditPage from "@/app/(app)/audit/page";
import ClientsPage from "@/app/(app)/clients/page";
import DemandePage from "@/app/(app)/demandes/[id]/page";
import ModifierDemandePage from "@/app/(app)/demandes/[id]/modifier/page";
import NouvelleDemandePage from "@/app/(app)/demandes/nouvelle/page";
import DemandesPage from "@/app/(app)/demandes/page";
import ParametresPage from "@/app/(app)/parametres/page";
import SimulationPage from "@/app/(app)/simulation/page";
import TableauDeBordPage from "@/app/(app)/tableau-de-bord/page";
import UtilisateursPage from "@/app/(app)/utilisateurs/page";
import ConnexionPage from "@/app/connexion/page";
import Home from "@/app/page";
import {
  afficher,
  client,
  demande,
  detail,
  evaluation,
  navigation,
  pageDe,
  simulerApi,
  utilisateur,
} from "./outils";

const bouton = (name: string | RegExp) => screen.findByRole("button", { name });
const refus = (status: number, message: string, details: object[] = []) => ({
  status,
  body: { code: "X", message, details },
});

describe("session", () => {
  it("connecte puis ouvre l'écran du rôle", async () => {
    const user = userEvent.setup();
    simulerApi({
      "POST /auth/login": ({ body }) =>
        (body as { mot_de_passe: string }).mot_de_passe === "bon"
          ? { body: utilisateur("RESPONSABLE") }
          : refus(423, "Compte verrouillé."),
    });
    afficher(<ConnexionPage />);
    await user.type(screen.getByLabelText("Adresse e-mail"), "a@example.com");
    await user.type(screen.getByLabelText("Mot de passe"), "faux");
    await user.click(await bouton("Se connecter"));
    expect(await screen.findByRole("alert")).toHaveTextContent("Compte verrouillé.");
    await user.clear(screen.getByLabelText("Mot de passe"));
    await user.type(screen.getByLabelText("Mot de passe"), "bon");
    await user.click(await bouton("Se connecter"));
    await waitFor(() => expect(navigation.router.replace).toHaveBeenCalledWith("/tableau-de-bord"));
  });

  it("envoie une personne connectée vers son écran", async () => {
    simulerApi({ "POST /auth/refresh": { body: utilisateur("AUDITEUR") } });
    afficher(<Home />);
    await waitFor(() => expect(navigation.router.replace).toHaveBeenCalledWith("/audit"));
  });

  it("présente l'application à un visiteur sans le rediriger", async () => {
    simulerApi({});
    afficher(<Home />, null);
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("règles claires");
    expect(screen.getByRole("link", { name: "Connexion" })).toHaveAttribute("href", "/connexion");
    expect(document.getElementById("exemple")).toHaveTextContent(/91 829 XAF/);
    expect(navigation.router.replace).not.toHaveBeenCalled();
  });

  it("laisse arrêter puis relancer l'animation de l'accueil", async () => {
    simulerApi({});
    afficher(<Home />, null);
    await userEvent.click(await bouton("Arrêter l'animation"));
    expect(document.querySelector("[data-pause='true']")).not.toBeNull();
    await userEvent.click(await bouton("Relancer l'animation"));
    expect(document.querySelector("[data-pause='true']")).toBeNull();
  });

  it("bascule entre thème sombre et clair, et retient le choix", async () => {
    document.documentElement.dataset.theme = "dark";
    afficher(<ConnexionPage />);
    await userEvent.click(await bouton("Changer de thème"));
    expect(document.documentElement.dataset.theme).toBe("light");
    expect(document.cookie).toContain("theme=light");
    await userEvent.click(await bouton("Changer de thème"));
    expect(document.cookie).toContain("theme=dark");
  });

  it("montre la navigation du rôle puis déconnecte", async () => {
    navigation.pathname = "/clients";
    simulerApi({ "POST /auth/logout": { status: 204 } });
    afficher(<AppLayout>contenu</AppLayout>, utilisateur("ANALYSTE"));
    expect(screen.getByRole("link", { name: "Clients" })).toHaveAttribute("aria-current", "page");
    expect(screen.queryByRole("link", { name: "Simulation" })).toBeNull();
    await userEvent.click(await bouton("Se déconnecter"));
    await waitFor(() => expect(navigation.router.replace).toHaveBeenCalledWith("/connexion"));
    expect(screen.queryByText("contenu")).toBeNull();
  });
});

describe("clients", () => {
  it("affiche les refus de l'API sous les champs, puis enregistre", async () => {
    const user = userEvent.setup();
    let refuser = true;
    const appels = simulerApi({
      "GET /clients": pageDe(client),
      "PATCH /clients/41": () =>
        refuser
          ? refus(422, "Données invalides", [{ champ: "nom", message: "Nom refusé" }])
          : { body: client },
    });
    afficher(<ClientsPage />, utilisateur("CONSEILLER"));
    expect(await screen.findByText("09/03/1991 (35 ans)")).toBeVisible();
    await user.click(await bouton("Modifier Mballa Jean"));
    await user.click(await bouton("Enregistrer les modifications"));
    expect(await screen.findByText("Nom refusé")).toBeVisible();
    refuser = false;
    await user.click(await bouton("Enregistrer les modifications"));
    expect(await screen.findByText("Client C001 enregistré.")).toBeVisible();
    expect(appels.find((a) => a.cle.startsWith("PATCH"))!.body).not.toHaveProperty("identifiant");
  });

  it("n'offre aucune action à l'analyste et annonce une recherche vide", async () => {
    const user = userEvent.setup();
    simulerApi({ "GET /clients": ({ cle }) => (cle.includes("q=zz") ? pageDe() : pageDe(client)) });
    afficher(<ClientsPage />, utilisateur("ANALYSTE"));
    expect(await screen.findByText("Mballa Jean")).toBeVisible();
    expect(screen.queryByRole("button", { name: /Modifier|Nouveau|Anonymiser/ })).toBeNull();
    await user.type(screen.getByLabelText("Nom ou identifiant du client"), "zz{Enter}");
    expect(await screen.findByText(/Aucun client ne correspond/)).toBeVisible();
  });

  it("demande confirmation avant d'anonymiser", async () => {
    const user = userEvent.setup();
    const appels = simulerApi({
      "GET /clients": pageDe(client),
      "POST /clients/41/anonymiser": { body: client },
    });
    afficher(<ClientsPage />, utilisateur("RESPONSABLE"));
    await user.click(await bouton("Anonymiser Mballa Jean"));
    expect(appels.some((a) => a.cle.startsWith("POST"))).toBe(false);
    await user.click(await bouton("Anonymiser définitivement"));
    expect(await screen.findByText("Client anonymisé.")).toBeVisible();
  });
});

describe("demandes", () => {
  it("crée une seule demande même si la soumission échoue d'abord", async () => {
    const user = userEvent.setup();
    let panne = true;
    const appels = simulerApi({
      "GET /clients": pageDe(client),
      "POST /demandes": { status: 201, body: demande },
      "PATCH /demandes/9": { body: { ...demande, version: 4 } },
      "POST /demandes/9/soumettre": () =>
        panne ? refus(503, "Indisponible") : { body: evaluation },
    });
    afficher(<NouvelleDemandePage />, utilisateur("CONSEILLER"));
    await user.click(await bouton("Soumettre et évaluer"));
    expect(await screen.findByText("Choisissez un client.")).toBeVisible();
    await user.click(await bouton("Choisir un client"));
    await user.click(await bouton("C001 Mballa Jean"));
    await user.type(screen.getByLabelText("Référence"), "D001");
    await user.type(screen.getByLabelText("Montant (XAF)"), "2 000 000");
    await user.type(screen.getByLabelText("Durée (mois)"), "24");
    await user.type(screen.getByLabelText("Taux annuel (%)"), "9,5");
    await user.click(await bouton("Soumettre et évaluer"));
    expect(await screen.findByRole("alert")).toHaveTextContent("Indisponible");
    panne = false;
    await user.click(await bouton("Soumettre et évaluer"));
    await waitFor(() => expect(navigation.router.push).toHaveBeenCalledWith("/demandes/9"));
    expect(appels.filter((a) => a.cle === "POST /demandes")).toHaveLength(1);
    expect(appels.find((a) => a.cle === "POST /demandes")!.body).toEqual({
      client_id: 41,
      reference: "D001",
      type_credit: "CONSOMMATION",
      montant: 2000000,
      duree_mois: 24,
      taux_annuel: 9.5,
    });
    expect(appels.find((a) => a.cle === "PATCH /demandes/9")!.body).toMatchObject({ version: 3 });
  });

  it("n'ouvre la modification que pour un brouillon", async () => {
    navigation.params = { id: "9" };
    simulerApi({ "GET /demandes/9": { body: detail({ statut: "EN_ETUDE" }) } });
    afficher(<ModifierDemandePage />, utilisateur("CONSEILLER"));
    expect(await screen.findByText(/ne peut plus être modifiée/)).toBeVisible();
  });

  it("garde les filtres dans l'adresse et les applique à l'export", async () => {
    const user = userEvent.setup();
    navigation.pathname = "/demandes";
    navigation.search = "statut=EN_ETUDE&page=3";
    vi.stubGlobal("URL", Object.assign(URL, { createObjectURL: () => "#", revokeObjectURL() {} }));
    const appels = simulerApi({
      "GET /demandes": pageDe(demande),
      "GET /exports/demandes.csv": { body: "" },
    });
    afficher(<DemandesPage />, utilisateur("RESPONSABLE"));
    expect(await screen.findByRole("link", { name: "D001" })).toHaveAttribute(
      "href",
      "/demandes/9",
    );
    await user.selectOptions(screen.getByLabelText("Type"), "AUTO");
    expect(navigation.router.replace).toHaveBeenCalledWith(
      "/demandes?statut=EN_ETUDE&type_credit=AUTO",
      { scroll: false },
    );
    await user.click(await bouton("Exporter en CSV"));
    await waitFor(() =>
      expect(appels.at(-1)!.cle).toBe("GET /exports/demandes.csv?statut=EN_ETUDE"),
    );
  });

  const ouvrir = (fiche: object, role: Parameters<typeof utilisateur>[0], id = 1) => {
    navigation.params = { id: "9" };
    const appels = simulerApi({
      "GET /demandes/9": { body: detail(fiche) },
      "GET /demandes/9/evaluations": { body: [evaluation] },
      "POST /demandes/9/decision": { body: {} },
      "POST /demandes/9/contester": refus(409, "Déjà contestée."),
    });
    afficher(<DemandePage />, utilisateur(role, id));
    return appels;
  };

  it("affiche le résultat de D001 comme la maquette", async () => {
    ouvrir({ statut: "APPROUVEE" }, "CONSEILLER");
    const titre = await screen.findByRole("heading", { name: "Résultat d'évaluation" });
    const resultat = within(titre.closest("section")!);
    expect(resultat.getByText("82")).toBeVisible();
    expect(resultat.getByText(/91\s829\sXAF/)).toBeVisible();
    expect(resultat.getByText("Score 82 ≥ 60")).toBeVisible();
    expect(screen.queryByRole("button", { name: /Soumettre|Contester/ })).toBeNull();
  });

  it("exige un motif pour décider et l'envoie avec la décision", async () => {
    const user = userEvent.setup();
    const appels = ouvrir({ statut: "EN_ETUDE" }, "ANALYSTE", 2);
    await user.type(await screen.findByLabelText("Motif de la décision"), "abc");
    await user.click(await bouton("Rejeter"));
    expect(
      await screen.findByText(/au moins 5 caractères/i, { selector: ".text-bad" }),
    ).toBeVisible();
    await user.type(screen.getByLabelText("Motif de la décision"), "def");
    await user.click(await bouton("Rejeter"));
    await waitFor(() =>
      expect(appels.find((a) => a.cle.endsWith("/decision"))?.body).toEqual({
        motif: "abcdef",
        decision: "REJETEE",
      }),
    );
  });

  it("empêche le créateur de décider", async () => {
    ouvrir({ statut: "EN_ETUDE", cree_par: 2 }, "RESPONSABLE", 2);
    expect(await screen.findByText(/une autre personne doit rendre la décision/)).toBeVisible();
    expect(screen.queryByRole("button", { name: "Approuver" })).toBeNull();
  });

  it("affiche le refus d'une seconde contestation", async () => {
    const user = userEvent.setup();
    ouvrir({ statut: "REJETEE", contestable: true }, "CONSEILLER");
    await user.type(await screen.findByLabelText("Motif de la contestation"), "Erreur de saisie");
    await user.click(await bouton("Contester le rejet"));
    expect(await screen.findByRole("alert")).toHaveTextContent("Déjà contestée.");
  });

  it("signale une demande introuvable", async () => {
    navigation.params = { id: "9" };
    simulerApi({
      "GET /demandes/9": refus(404, "Demande introuvable."),
      "GET /demandes/9/evaluations": refus(404, "Demande introuvable."),
    });
    afficher(<DemandePage />, utilisateur("CONSEILLER"));
    expect(await screen.findByRole("alert")).toHaveTextContent("Demande introuvable.");
  });
});

describe("simulation et pilotage", () => {
  it("simule sans appeler autre chose que la simulation", async () => {
    const user = userEvent.setup();
    const appels = simulerApi({ "POST /simulations": { body: evaluation } });
    afficher(<SimulationPage />, utilisateur("CONSEILLER"));
    await user.type(screen.getByLabelText("Revenu mensuel (XAF)"), "650000");
    await user.type(screen.getByLabelText("Charges mensuelles (XAF)"), "120000");
    await user.type(screen.getByLabelText("Montant (XAF)"), "2000000");
    await user.type(screen.getByLabelText("Durée (mois)"), "24");
    await user.type(screen.getByLabelText("Taux annuel (%)"), "9,5");
    await user.click(await bouton("Simuler"));
    expect(await screen.findByText("Acceptée")).toBeVisible();
    expect(appels.map((a) => a.cle)).toEqual(["POST /simulations"]);
  });

  it("complète à zéro les décisions absentes du tableau de bord", async () => {
    simulerApi({
      "GET /tableau-de-bord": {
        body: {
          par_decision: [{ libelle: "ACCEPTEE", nombre: 2, montant: 2500000 }],
          par_statut: [{ libelle: "APPROUVEE", nombre: 2, montant: 2500000 }],
          total_demandes: 2,
          montant_total: 2500000,
          delai_moyen_secondes: 7200,
        },
      },
    });
    afficher(<TableauDeBordPage />, utilisateur("RESPONSABLE"));
    const tableau = await screen.findByRole("table", { name: "Demandes par décision automatique" });
    expect(within(tableau).getByRole("row", { name: /Refusée 0 0\sXAF/ })).toBeVisible();
    expect(screen.getByText("2 h")).toBeVisible();
  });

  it("annonce un portefeuille vide", async () => {
    const vide = { par_decision: [], par_statut: [], total_demandes: 0, montant_total: 0 };
    simulerApi({ "GET /tableau-de-bord": { body: { ...vide, delai_moyen_secondes: null } } });
    afficher(<TableauDeBordPage />, utilisateur("RESPONSABLE"));
    expect(await screen.findByText("Aucune demande dans le portefeuille.")).toBeVisible();
  });
});

describe("administration", () => {
  const version = {
    id: 1,
    version: 1,
    seuil_score_accept: 60,
    seuil_score_etude: 40,
    seuil_taux_effort: 40,
    penalite_incident: 10,
    actif: true,
    cree_le: "2026-12-14T10:00:00Z",
  };

  it("part des paramètres actifs et n'active qu'après confirmation", async () => {
    const user = userEvent.setup();
    const suivante = { ...version, id: 2, version: 2, seuil_score_accept: 70, actif: false };
    const appels = simulerApi({
      "GET /parametres-scoring": { body: [suivante, version] },
      "POST /parametres-scoring": { status: 201, body: suivante },
      "POST /parametres-scoring/2/activer": { body: { ...suivante, actif: true } },
    });
    afficher(<ParametresPage />, utilisateur("ADMIN"));
    await screen.findByText("Active");
    await user.click(await bouton("Nouvelle version"));
    const champ = await screen.findByLabelText("Score minimal pour accepter");
    expect(champ).toHaveValue("60");
    await user.clear(champ);
    await user.type(champ, "70");
    await user.click(await bouton("Créer la version"));
    expect(await screen.findByText(/Version 2 créée/)).toBeVisible();
    await user.click(await bouton("Activer la version 2"));
    await user.click(await bouton("Activer la version"));
    expect(await screen.findByText("Version 2 activée.")).toBeVisible();
    expect(appels.find((a) => a.cle === "POST /parametres-scoring")!.body).toMatchObject({
      seuil_score_accept: 70,
      penalite_incident: 10,
    });
  });

  it("gère les comptes sans permettre de désactiver le sien", async () => {
    const user = userEvent.setup();
    const moi = utilisateur("ADMIN", 1);
    const autre = { ...utilisateur("ANALYSTE", 2), nom: "Paul" };
    const appels = simulerApi({
      "GET /utilisateurs": pageDe(moi, autre),
      "POST /utilisateurs": refus(409, "Un compte existe déjà avec cet e-mail."),
      "PATCH /utilisateurs/2": { body: { ...autre, actif: false } },
    });
    afficher(<UtilisateursPage />, moi);
    await user.click(await bouton("Désactiver le compte de Paul"));
    expect(await screen.findByText("Compte de Paul désactivé.")).toBeVisible();
    expect(
      screen.queryByRole("button", { name: "Désactiver le compte de Awa Conseil" }),
    ).toBeNull();

    await user.click(await bouton("Réinitialiser le mot de passe de Paul"));
    await user.type(await screen.findByLabelText("Nouveau mot de passe"), "x".repeat(12));
    await user.click(await bouton("Réinitialiser le mot de passe"));
    expect(await screen.findByText("Mot de passe de Paul réinitialisé.")).toBeVisible();
    expect(appels.at(-1)!.body).toEqual({ mot_de_passe: "x".repeat(12) });

    await user.click(await bouton("Nouveau compte"));
    await user.type(await screen.findByLabelText("Nom complet"), "Luc");
    await user.type(screen.getByLabelText("Adresse e-mail"), "luc@example.com");
    await user.selectOptions(screen.getByLabelText("Rôle"), "AUDITEUR");
    await user.type(screen.getByLabelText("Mot de passe initial"), "x".repeat(12));
    await user.click(await bouton("Créer le compte"));
    expect(await screen.findByRole("alert")).toHaveTextContent("Un compte existe déjà");
    expect(appels.at(-1)!.body).toMatchObject({ agence_code: null, role: "AUDITEUR" });
  });

  it("filtre le journal d'audit", async () => {
    const user = userEvent.setup();
    const ligne = {
      id: 1,
      horodatage: "2026-12-14T10:00:00Z",
      acteur_id: 3,
      action: "DEMANDE_SOUMISE",
      entite: "demande_credit",
      entite_id: 9,
      correlation_id: "abc",
      details: { score: 82 },
    };
    const appels = simulerApi({
      "GET /audit": ({ cle }) => (cle.includes("CLIENT_CREE") ? pageDe() : pageDe(ligne)),
    });
    afficher(<AuditPage />, utilisateur("AUDITEUR"));
    expect(
      await screen.findByRole("row", { name: /n° 3 Demande soumise Demande n° 9/ }),
    ).toBeVisible();
    await user.type(screen.getByLabelText("Numéro de l'acteur"), "a3");
    await waitFor(() => expect(appels.at(-1)!.cle).toBe("GET /audit?acteur_id=3&page=1"));
    await user.selectOptions(screen.getByLabelText("Action"), "CLIENT_CREE");
    expect(await screen.findByText(/Aucune action ne correspond/)).toBeVisible();
  });
});
