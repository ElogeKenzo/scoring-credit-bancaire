"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import { useForm } from "react-hook-form";
import type { z } from "zod";

import { PageHeader } from "@/components/page-header";
import { Button } from "@/components/ui/button";
import { ErrorMessage } from "@/components/ui/feedback";
import { Input } from "@/components/ui/field";
import { CreditFields } from "@/features/credit-fields";
import { EvaluationResult } from "@/features/evaluation";
import { api } from "@/lib/api";
import { applyApiError } from "@/lib/forms";
import type { Evaluation } from "@/lib/types";
import { simulationSchema } from "@/lib/validation";

export default function SimulationPage() {
  const [rejection, setRejection] = useState<Error | null>(null);
  const { register, handleSubmit, setError, formState } = useForm({
    resolver: zodResolver(simulationSchema),
    defaultValues: {
      revenu_mensuel: "",
      charges_mensuelles: "",
      incidents_paiement: "0",
      montant: "",
      duree_mois: "",
      taux_annuel: "",
    },
  });
  const simulate = useMutation({
    mutationFn: (body: z.output<typeof simulationSchema>) =>
      api<Evaluation>("/simulations", { method: "POST", body }),
    onMutate: () => setRejection(null),
    onError: (error) =>
      setRejection(applyApiError(error, Object.keys(simulationSchema.shape), setError)),
  });
  const { errors } = formState;

  return (
    <>
      <PageHeader title="Simulation" />
      <p className="text-muted -mt-4 mb-6">Rien n&apos;est enregistré.</p>
      <div className="grid items-start gap-6 lg:grid-cols-2">
        <form
          noValidate
          className="bg-surface border-line grid gap-4 rounded-lg border p-6 sm:grid-cols-2"
          onSubmit={handleSubmit((values) => simulate.mutate(values))}
        >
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
          <Input
            label="Incidents de paiement"
            inputMode="numeric"
            error={errors.incidents_paiement?.message}
            {...register("incidents_paiement")}
          />
          <CreditFields register={register} errors={errors} />
          <div className="grid gap-4 sm:col-span-2">
            <ErrorMessage error={rejection} />
            <Button type="submit" variant="primary" pending={simulate.isPending}>
              Simuler
            </Button>
          </div>
        </form>
        <div aria-live="polite">
          {simulate.data && (
            <section className="bg-surface border-line rounded-lg border p-6">
              <h2 className="mb-4 text-lg font-bold">Résultat de la simulation</h2>
              <EvaluationResult evaluation={simulate.data} />
            </section>
          )}
        </div>
      </div>
    </>
  );
}
