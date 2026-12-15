import type { FieldValues, Path, UseFormSetError } from "react-hook-form";

import { ApiError } from "./api";

/** Place chaque règle refusée par l'API sous son champ ; rend l'erreur s'il en reste une. */
export function applyApiError<T extends FieldValues>(
  error: unknown,
  fields: readonly string[],
  setError: UseFormSetError<T>,
): Error | null {
  if (!(error instanceof Error)) return null;
  const known =
    error instanceof ApiError
      ? error.details.filter((d) => d.champ && d.message && fields.includes(d.champ))
      : [];
  known.forEach((d) =>
    setError(d.champ as Path<T>, { message: d.message }, { shouldFocus: d === known[0] }),
  );
  const details = error instanceof ApiError ? error.details.length : 0;
  return known.length > 0 && known.length === details ? null : error;
}
