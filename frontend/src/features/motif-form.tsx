"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";

import { Button } from "@/components/ui/button";
import { ErrorMessage } from "@/components/ui/feedback";
import { Textarea } from "@/components/ui/field";
import { api } from "@/lib/api";
import type { DecisionAnalyste, Demande } from "@/lib/types";
import { motifSchema } from "@/lib/validation";

const CHOIX = [
  ["APPROUVEE", "Approuver", "primary"],
  ["REJETEE", "Rejeter", "danger"],
  ["RETOURNEE", "Retourner au conseiller", "secondary"],
] as const;

type Props = {
  demande: Demande;
  kind: "decision" | "contester";
  onDone: (message: string) => void;
};

/** Décision de l'analyste ou contestation du conseiller : le motif est toujours obligatoire. */
export function MotifForm({ demande, kind, onDone }: Props) {
  const queries = useQueryClient();
  const { register, handleSubmit, formState } = useForm({
    resolver: zodResolver(motifSchema),
    defaultValues: { motif: "" },
  });
  const send = useMutation({
    mutationFn: (body: { motif: string; decision?: DecisionAnalyste }) =>
      api(`/demandes/${demande.id}/${kind}`, { method: "POST", body }),
    onSuccess: async () => {
      onDone(kind === "decision" ? "Décision enregistrée." : "Contestation enregistrée.");
      await queries.invalidateQueries({ queryKey: ["demandes"] });
    },
  });
  const decide = (decision?: DecisionAnalyste) =>
    handleSubmit(({ motif }) => send.mutate({ motif, ...(decision && { decision }) }));

  return (
    <form noValidate className="grid gap-4" onSubmit={(event) => event.preventDefault()}>
      <Textarea
        label={kind === "decision" ? "Motif de la décision" : "Motif de la contestation"}
        hint={
          kind === "decision"
            ? "Au moins 5 caractères."
            : "Au moins 5 caractères. Un rejet ne peut être contesté qu'une fois."
        }
        error={formState.errors.motif?.message}
        {...register("motif")}
      />
      <ErrorMessage error={send.error} />
      <div className="flex flex-wrap gap-2">
        {kind === "contester" ? (
          <Button variant="primary" pending={send.isPending} onClick={decide()}>
            Contester le rejet
          </Button>
        ) : (
          CHOIX.map(([decision, label, variant]) => (
            <Button
              key={decision}
              variant={variant}
              pending={send.isPending}
              onClick={decide(decision)}
            >
              {label}
            </Button>
          ))
        )}
      </div>
    </form>
  );
}
