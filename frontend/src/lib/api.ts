import type { Utilisateur } from "./types";

const BASE = "/api/v1";

export type DetailErreur = { champ?: string; regle?: string; message?: string };

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
    readonly details: DetailErreur[] = [],
  ) {
    super(message);
  }
}

type Options = { method?: "GET" | "POST" | "PATCH"; body?: unknown };

const csrfToken = () => /(?:^|;\s*)csrf_token=([^;]*)/.exec(document.cookie)?.[1];

async function send(path: string, { method = "GET", body }: Options): Promise<Response> {
  const headers = new Headers();
  const csrf = csrfToken();
  if (csrf && method !== "GET") headers.set("X-CSRF-Token", decodeURIComponent(csrf));
  if (body !== undefined) headers.set("Content-Type", "application/json");
  try {
    return await fetch(BASE + path, {
      method,
      headers,
      credentials: "same-origin",
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, "Serveur injoignable. Vérifiez votre connexion, puis réessayez.");
  }
}

async function toError(response: Response): Promise<ApiError> {
  const data = await response.json().catch(() => null);
  const message = data?.message ?? "Le service ne répond pas correctement. Réessayez.";
  return new ApiError(response.status, message, data?.details);
}

let renewal: Promise<Utilisateur> | undefined;

/**
 * Renouvelle la session et rend l'utilisateur courant. Le jeton ne sert qu'une fois : un seul
 * appel à la fois, y compris entre les onglets du navigateur.
 */
export function renewSession(): Promise<Utilisateur> {
  const run = async () => {
    const response = await send("/auth/refresh", { method: "POST" });
    if (!response.ok) throw await toError(response);
    return (await response.json()) as Utilisateur;
  };
  const locked = async () =>
    navigator.locks ? await navigator.locks.request("session", run) : await run();
  renewal ??= locked().finally(() => {
    renewal = undefined;
  });
  return renewal;
}

async function request(path: string, options: Options): Promise<Response> {
  let response = await send(path, options);
  if (response.status === 401 && path !== "/auth/login") {
    await renewSession();
    response = await send(path, options);
  }
  if (!response.ok) throw await toError(response);
  return response;
}

export async function api<T>(path: string, options: Options = {}): Promise<T> {
  const response = await request(path, options);
  return (response.status === 204 ? undefined : await response.json()) as T;
}

export async function download(path: string, filename: string): Promise<void> {
  const url = URL.createObjectURL(await (await request(path, {})).blob());
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

/** Chaîne de requête sans les filtres vides. */
export function query(filters: Record<string, string | number | undefined>): string {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(filters)) {
    if (value !== undefined && value !== "") params.set(key, String(value));
  }
  return params.size ? `?${params}` : "";
}
