import { useId, type ComponentProps, type ReactNode } from "react";

import { cn } from "@/lib/utils";

const control =
  "bg-input border-field aria-invalid:border-bad min-h-10 w-full rounded-xl border px-3.5 py-2 aria-invalid:border-2";

type Shared = { label: string; error?: string; hint?: string };

/** Étiquette, aide et erreur reliées au champ pour les lecteurs d'écran. */
function useField({ error, hint }: Pick<Shared, "error" | "hint">) {
  const id = useId();
  const describedBy = [hint && `${id}-aide`, error && `${id}-erreur`].filter(Boolean).join(" ");
  return {
    id,
    "aria-invalid": error ? true : undefined,
    "aria-describedby": describedBy || undefined,
  };
}

function Frame({ id, label, error, hint, children }: Shared & { id: string; children: ReactNode }) {
  return (
    <div>
      <label htmlFor={id} className="mb-1 block text-sm font-semibold">
        {label}
      </label>
      {children}
      {hint && (
        <p id={`${id}-aide`} className="text-muted mt-1 text-sm">
          {hint}
        </p>
      )}
      {error && (
        <p id={`${id}-erreur`} className="text-bad mt-1 text-sm font-medium">
          {error}
        </p>
      )}
    </div>
  );
}

export function Input({
  label,
  error,
  hint,
  className,
  ...props
}: ComponentProps<"input"> & Shared) {
  const field = useField({ error, hint });
  return (
    <Frame id={field.id} label={label} error={error} hint={hint}>
      <input {...field} className={cn(control, "read-only:bg-page", className)} {...props} />
    </Frame>
  );
}

export function Textarea({ label, error, hint, ...props }: ComponentProps<"textarea"> & Shared) {
  const field = useField({ error, hint });
  return (
    <Frame id={field.id} label={label} error={error} hint={hint}>
      <textarea {...field} rows={4} className={control} {...props} />
    </Frame>
  );
}

type SelectProps = ComponentProps<"select"> &
  Shared & { options: Record<string, string>; placeholder?: string };

export function Select({ label, error, hint, options, placeholder, ...props }: SelectProps) {
  const field = useField({ error, hint });
  return (
    <Frame id={field.id} label={label} error={error} hint={hint}>
      <select {...field} className={control} {...props}>
        {placeholder && <option value="">{placeholder}</option>}
        {Object.entries(options).map(([value, text]) => (
          <option key={value} value={value}>
            {text}
          </option>
        ))}
      </select>
    </Frame>
  );
}
