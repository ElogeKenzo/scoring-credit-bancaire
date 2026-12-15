"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { useForm } from "react-hook-form";
import type { z } from "zod";

import { Button } from "@/components/ui/button";
import { ErrorMessage } from "@/components/ui/feedback";
import { Input } from "@/components/ui/field";
import { api } from "@/lib/api";
import { applyApiError } from "@/lib/forms";
import type { Client } from "@/lib/types";
import { clientSchema } from "@/lib/validation";

type Props = { client?: Client; onSaved: (client: Client) => void };

/** Création, ou modification si `client` est fourni (l'identifiant ne change plus). */
export function ClientForm({ client, onSaved }: Props) {
  const queries = useQueryClient();
  const [rejection, setRejection] = useState<Error | null>(null);
  const { register, handleSubmit, setError, formState } = useForm({
    resolver: zodResolver(clientSchema),
    defaultValues: {
      identifiant: client?.identifiant ?? "",
      nom: client?.nom ?? "",
      date_naissance: client?.date_naissance ?? "",
      revenu_mensuel: client ? String(client.revenu_mensuel) : "",
      charges_mensuelles: client ? String(client.charges_mensuelles) : "",
      incidents_paiement: String(client?.incidents_paiement ?? 0),
    },
  });
  const save = useMutation({
    mutationFn: ({ identifiant, ...fields }: z.output<typeof clientSchema>) =>
      client
        ? api<Client>(`/clients/${client.id}`, { method: "PATCH", body: fields })
        : api<Client>("/clients", { method: "POST", body: { identifiant, ...fields } }),
    onMutate: () => setRejection(null),
    onSuccess: async (saved) => {
      await queries.invalidateQueries({ queryKey: ["clients"] });
      onSaved(saved);
    },
    onError: (error) =>
      setRejection(applyApiError(error, Object.keys(clientSchema.shape), setError)),
  });
  const { errors } = formState;

  return (
    <form noValidate className="grid gap-4" onSubmit={handleSubmit((v) => save.mutate(v))}>
      <div className="grid gap-4 sm:grid-cols-2">
        <Input
          label="Identifiant"
          readOnly={!!client}
          autoComplete="off"
          error={errors.identifiant?.message}
          {...register("identifiant")}
        />
        <Input
          label="Date de naissance"
          type="date"
          error={errors.date_naissance?.message}
          {...register("date_naissance")}
        />
      </div>
      <Input
        label="Nom complet"
        autoComplete="off"
        error={errors.nom?.message}
        {...register("nom")}
      />
      <div className="grid gap-4 sm:grid-cols-2">
        <Input
          label="Revenu mensuel (XAF)"
          inputMode="numeric"
          error={errors.revenu_mensuel?.message}
          {...register("revenu_mensuel")}
        />
        <Input
          label="Charges mensuelles (XAF)"
          inputMode="numeric"
          error={errors.charges_mensuelles?.message}
          {...register("charges_mensuelles")}
        />
      </div>
      <Input
        label="Incidents de paiement"
        inputMode="numeric"
        error={errors.incidents_paiement?.message}
        {...register("incidents_paiement")}
      />
      <ErrorMessage error={rejection} />
      <div className="flex justify-end">
        <Button type="submit" variant="primary" pending={save.isPending}>
          {client ? "Enregistrer les modifications" : "Créer le client"}
        </Button>
      </div>
    </form>
  );
}
