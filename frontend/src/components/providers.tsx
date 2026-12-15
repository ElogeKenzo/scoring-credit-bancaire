"use client";

import { MutationCache, QueryCache, QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { setNonce } from "get-nonce";
import { useState, type ReactNode } from "react";

import { ApiError } from "@/lib/api";
import { SESSION } from "@/lib/session";

export function createQueryClient(): QueryClient {
  // Session perdue : l'espace de travail renvoie alors vers la connexion.
  const onError = (error: Error) => {
    if (error instanceof ApiError && error.status === 401) client.setQueryData(SESSION, null);
  };
  const client = new QueryClient({
    queryCache: new QueryCache({ onError }),
    mutationCache: new MutationCache({ onError }),
    defaultOptions: {
      queries: {
        staleTime: 10_000,
        retry: (count, error) => count < 2 && (!(error instanceof ApiError) || error.status === 0),
      },
    },
  });
  return client;
}

export function Providers({ nonce, children }: { nonce: string; children: ReactNode }) {
  const [client] = useState(() => {
    // Feuille de style injectée par les boîtes de dialogue Radix : autorisée par le nonce.
    setNonce(nonce);
    return createQueryClient();
  });
  return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
}
