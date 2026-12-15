"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";
import type { z } from "zod";

import { Button } from "@/components/ui/button";
import { ErrorMessage } from "@/components/ui/feedback";
import { Input, Select } from "@/components/ui/field";
import { ClientPicker } from "@/features/client-picker";
import { CreditFields } from "@/features/credit-fields";
import { api } from "@/lib/api";
import { applyApiError } from "@/lib/forms";
import { TYPES_CREDIT } from "@/lib/libelles";
import type { Demande } from "@/lib/types";
import { demandeSchema } from "@/lib/validation";

type Save = { values: z.output<typeof demandeSchema>; submit: boolean };

/** Saisie d'une demande (maquette 1) : enregistrer en brouillon, ou soumettre et évaluer. */
export function DemandeForm({ demande }: { demande?: Demande }) {
  const router = useRouter();
  const queries = useQueryClient();
  // Un brouillon créé dont la soumission échoue est ensuite modifié, jamais créé deux fois.
  const [draft, setDraft] = useState(demande);
  const [client, setClient] = useState(demande?.client);
  const [rejection, setRejection] = useState<Error | null>(null);
  const { register, handleSubmit, setValue, setError, formState } = useForm({
    resolver: zodResolver(demandeSchema),
    defaultValues: {
      client_id: demande?.client.id,
      reference: demande?.reference ?? "",
      type_credit: demande?.type_credit ?? "CONSOMMATION",
      montant: demande ? String(demande.montant) : "",
      duree_mois: demande ? String(demande.duree_mois) : "",
      taux_annuel: demande ? String(demande.taux_annuel).replace(".", ",") : "",
    },
  });
  const { errors } = formState;

  const save = useMutation({
    mutationFn: async ({ values: { reference, ...fields }, submit }: Save) => {
      const saved = draft
        ? await api<Demande>(`/demandes/${draft.id}`, {
            method: "PATCH",
            body: { ...fields, version: draft.version },
          })
        : await api<Demande>("/demandes", { method: "POST", body: { reference, ...fields } });
      setDraft(saved);
      if (submit) await api(`/demandes/${saved.id}/soumettre`, { method: "POST" });
      return saved;
    },
    onMutate: () => setRejection(null),
    onSuccess: (saved) => router.push(`/demandes/${saved.id}`),
    onError: (error) =>
      setRejection(applyApiError(error, Object.keys(demandeSchema.shape), setError)),
    onSettled: () => queries.invalidateQueries({ queryKey: ["demandes"] }),
  });
  const send = (submit: boolean) => handleSubmit((values) => save.mutate({ values, submit }));
  const busy = save.isPending || save.isSuccess;

  return (
    <form
      noValidate
      className="bg-surface border-line grid max-w-2xl gap-4 rounded-lg border p-6"
      onSubmit={send(true)}
    >
      <ClientPicker
        value={client}
        error={errors.client_id?.message}
        onChange={(chosen) => {
          setClient(chosen);
          setValue("client_id", chosen.id, { shouldValidate: true });
        }}
      />
      <div className="grid gap-4 sm:grid-cols-2">
        <Input
          label="Référence"
          readOnly={!!draft}
          autoComplete="off"
          error={errors.reference?.message}
          {...register("reference")}
        />
        <Select
          label="Type"
          options={TYPES_CREDIT}
          error={errors.type_credit?.message}
          {...register("type_credit")}
        />
      </div>
      <div className="grid gap-4 sm:grid-cols-3">
        <CreditFields register={register} errors={errors} />
      </div>
      <ErrorMessage error={rejection} />
      <div className="flex flex-wrap gap-2">
        <Button type="submit" variant="primary" pending={busy}>
          Soumettre et évaluer
        </Button>
        <Button pending={busy} onClick={send(false)}>
          Enregistrer en brouillon
        </Button>
      </div>
    </form>
  );
}
