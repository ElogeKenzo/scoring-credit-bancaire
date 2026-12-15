import type { FieldErrors, UseFormRegister } from "react-hook-form";

import { Input } from "@/components/ui/field";

type Values = { montant: string; duree_mois: string; taux_annuel: string };

/** Montant, durée et taux : communs à la demande et à la simulation. */
export function CreditFields<T extends Values>(props: {
  register: UseFormRegister<T>;
  errors: FieldErrors<T>;
}) {
  // Les deux formulaires contiennent ces trois champs ; leur type exact importe peu ici.
  const register = props.register as unknown as UseFormRegister<Values>;
  const errors = props.errors as FieldErrors<Values>;
  return (
    <>
      <Input
        label="Montant (XAF)"
        inputMode="numeric"
        error={errors.montant?.message}
        {...register("montant")}
      />
      <Input
        label="Durée (mois)"
        inputMode="numeric"
        error={errors.duree_mois?.message}
        {...register("duree_mois")}
      />
      <Input
        label="Taux annuel (%)"
        inputMode="decimal"
        error={errors.taux_annuel?.message}
        {...register("taux_annuel")}
      />
    </>
  );
}
