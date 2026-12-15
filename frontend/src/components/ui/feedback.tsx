import { CircleAlert, CircleCheck } from "lucide-react";
import type { ReactNode } from "react";

export function ErrorMessage({ error }: { error: Error | null | undefined }) {
  if (!error) return null;
  return (
    <p role="alert" className="bg-bad-tint text-bad flex gap-2 rounded-md px-4 py-3 text-sm">
      <CircleAlert className="mt-0.5 size-4 shrink-0" aria-hidden />
      {error.message}
    </p>
  );
}

/** Zone toujours présente : son contenu est annoncé dès qu'il change. */
export function StatusMessage({ children }: { children?: ReactNode }) {
  return (
    <div role="status" className="contents">
      {children && (
        <p className="bg-good-tint text-good flex gap-2 rounded-md px-4 py-3 text-sm">
          <CircleCheck className="mt-0.5 size-4 shrink-0" aria-hidden />
          {children}
        </p>
      )}
    </div>
  );
}

export function Loading() {
  return (
    <p role="status" className="text-muted py-6">
      Chargement…
    </p>
  );
}

export function Empty({ children }: { children: ReactNode }) {
  return (
    <div className="bg-surface border-line text-muted rounded-lg border px-6 py-10 text-center">
      {children}
    </div>
  );
}
