"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";

import { api, ApiError, renewSession } from "./api";
import { NAVIGATION } from "./libelles";
import type { Utilisateur } from "./types";

export const SESSION = ["session"] as const;

/** `undefined` : chargement ; `null` : personne n'est connecté. */
export function useSession() {
  return useQuery<Utilisateur | null>({
    queryKey: SESSION,
    queryFn: () =>
      renewSession().catch((error: unknown) => {
        if (error instanceof ApiError && [401, 403].includes(error.status)) return null;
        throw error;
      }),
    staleTime: Infinity,
    gcTime: Infinity,
  });
}

export function useRole() {
  return useSession().data?.role;
}

export const accueil = (user: Utilisateur) => NAVIGATION[user.role][0]![0];

/** Change d'utilisateur ; aucune donnée du précédent ne reste en mémoire. */
export function useSetSession() {
  const client = useQueryClient();
  return (user: Utilisateur | null) => {
    // La session reste en cache : la supprimer en détacherait l'écran qui l'observe.
    client.removeQueries({ predicate: ({ queryKey }) => queryKey[0] !== SESSION[0] });
    client.setQueryData(SESSION, user);
  };
}

export function useLogout() {
  const setSession = useSetSession();
  return async () => {
    await api("/auth/logout", { method: "POST" });
    setSession(null);
  };
}
