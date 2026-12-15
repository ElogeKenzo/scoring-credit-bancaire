import { QueryClientProvider } from "@tanstack/react-query";
import { render } from "@testing-library/react";
import type { ReactNode } from "react";
import { vi } from "vitest";

import { createQueryClient } from "@/components/providers";
import { SESSION } from "@/lib/session";
import type { Demande, DemandeDetail, EvaluationHistorique, Role, Utilisateur } from "@/lib/types";

export const navigation = {
  router: { push: vi.fn(), replace: vi.fn() },
  pathname: "/",
  params: {} as Record<string, string>,
  search: "",
};

export const utilisateur = (role: Role, id = 1): Utilisateur => ({
  id,
  email: "test@example.com",
  nom: "Awa Conseil",
  role,
  agence_code: "AG001",
  agence_nom: "Agence Centrale de Douala",
  actif: true,
  verrouille_jusqua: null,
});

type Reponse = { status?: number; body?: unknown };
export type Appel = { cle: string; body: unknown; headers: Headers };

/** Simule l'API : `{"GET /clients": ...}`, sans la chaîne de requête. Rend les appels reçus. */
export function simulerApi(routes: Record<string, Reponse | ((appel: Appel) => Reponse)>) {
  const appels: Appel[] = [];
  vi.stubGlobal("fetch", async (url: string, init: RequestInit) => {
    const chemin = url.replace("/api/v1", "").split("?")[0];
    const appel = {
      cle: `${init.method} ${url.replace("/api/v1", "")}`,
      body: init.body ? JSON.parse(String(init.body)) : undefined,
      headers: new Headers(init.headers),
    };
    appels.push(appel);
    const route = routes[`${init.method} ${chemin}`];
    if (!route) throw new Error(`Appel inattendu : ${appel.cle}`);
    const { status = 200, body } = typeof route === "function" ? route(appel) : route;
    return new Response(status === 204 ? null : JSON.stringify(body), { status });
  });
  return appels;
}

export function afficher(page: ReactNode, user?: Utilisateur | null) {
  const client = createQueryClient();
  if (user !== undefined) client.setQueryData(SESSION, user);
  return render(<QueryClientProvider client={client}>{page}</QueryClientProvider>);
}

export const pageDe = <T,>(...elements: T[]) => ({
  body: { elements, page: 1, size: 20, total: elements.length },
});

export const client = {
  id: 41,
  identifiant: "C001",
  nom: "Mballa Jean",
  date_naissance: "1991-03-09",
  age: 35,
  revenu_mensuel: 650000,
  charges_mensuelles: 120000,
  incidents_paiement: 0,
  cree_le: "2026-12-14T10:00:00Z",
  anonymise_le: null,
};

export const demande: Demande = {
  id: 9,
  client: { id: 41, identifiant: "C001", nom: "Mballa Jean" },
  reference: "D001",
  type_credit: "CONSOMMATION",
  montant: 2000000,
  duree_mois: 24,
  taux_annuel: 9.5,
  statut: "BROUILLON",
  cree_par: 1,
  cree_le: "2026-12-14T23:30:00Z",
  soumise_le: null,
  cloturee_le: null,
  version: 3,
};

export const detail = (changes: Partial<DemandeDetail> = {}): DemandeDetail => ({
  ...demande,
  historique: [
    { ancien_statut: null, nouveau_statut: "BROUILLON", change_le: "2026-12-14T10:00:00Z" },
  ],
  decisions: [],
  contestable: false,
  ...changes,
});

export const evaluation: EvaluationHistorique = {
  id: 1,
  version_regles: 1,
  ratio_endettement_pct: 18,
  score: 82,
  mensualite: 91829,
  taux_effort_pct: 33,
  decision_auto: "ACCEPTEE",
  motifs: ["Score 82 ≥ 60", "Taux d'effort 33 % ≤ 40 %"],
  entrees: {},
  calcule_le: "2026-12-14T10:00:00Z",
};
