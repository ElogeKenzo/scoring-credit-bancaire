"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CircleCheck } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import type { z } from "zod";

import { PageHeader } from "@/components/page-header";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { ErrorMessage, Loading, StatusMessage } from "@/components/ui/feedback";
import { Input } from "@/components/ui/field";
import { Table, type Column } from "@/components/ui/table";
import { api } from "@/lib/api";
import { formatInstant, formatPourcent } from "@/lib/format";
import { applyApiError } from "@/lib/forms";
import type { Parametre } from "@/lib/types";
import { parametreSchema } from "@/lib/validation";

const FIELDS = [
  ["seuil_score_accept", "Score minimal pour accepter"],
  ["seuil_score_etude", "Score minimal pour étudier"],
  ["seuil_taux_effort", "Taux d'effort maximal (%)"],
  ["penalite_incident", "Pénalité par incident (points)"],
] as const;

function VersionForm({ from, onSaved }: { from?: Parametre; onSaved: (p: Parametre) => void }) {
  const queries = useQueryClient();
  const [rejection, setRejection] = useState<Error | null>(null);
  const { register, handleSubmit, setError, formState } = useForm({
    resolver: zodResolver(parametreSchema),
    defaultValues: {
      seuil_score_accept: String(from?.seuil_score_accept ?? ""),
      seuil_score_etude: String(from?.seuil_score_etude ?? ""),
      seuil_taux_effort: String(from?.seuil_taux_effort ?? ""),
      penalite_incident: String(from?.penalite_incident ?? ""),
    },
  });
  const save = useMutation({
    mutationFn: (body: z.output<typeof parametreSchema>) =>
      api<Parametre>("/parametres-scoring", { method: "POST", body }),
    onSuccess: async (saved) => {
      await queries.invalidateQueries({ queryKey: ["parametres"] });
      onSaved(saved);
    },
    onError: (error) =>
      setRejection(applyApiError(error, Object.keys(parametreSchema.shape), setError)),
  });
  return (
    <form noValidate className="grid gap-4" onSubmit={handleSubmit((v) => save.mutate(v))}>
      {FIELDS.map(([name, label]) => (
        <Input
          key={name}
          label={label}
          inputMode="numeric"
          error={formState.errors[name]?.message}
          {...register(name)}
        />
      ))}
      <ErrorMessage error={rejection} />
      <div className="flex justify-end">
        <Button type="submit" variant="primary" pending={save.isPending}>
          Créer la version
        </Button>
      </div>
    </form>
  );
}

export default function ParametresPage() {
  const queries = useQueryClient();
  const [creating, setCreating] = useState(false);
  const [activating, setActivating] = useState<Parametre | null>(null);
  const [notice, setNotice] = useState("");
  const { data, error } = useQuery({
    queryKey: ["parametres"],
    queryFn: () => api<Parametre[]>("/parametres-scoring"),
  });
  const activate = useMutation({
    mutationFn: (p: Parametre) =>
      api<Parametre>(`/parametres-scoring/${p.id}/activer`, { method: "POST" }),
    onSuccess: async (saved) => {
      await queries.invalidateQueries({ queryKey: ["parametres"] });
      setActivating(null);
      setNotice(`Version ${saved.version} activée.`);
    },
  });

  const columns: Column<Parametre>[] = [
    { header: "Version", cell: (p) => p.version },
    { header: "Score accepté", cell: (p) => `≥ ${p.seuil_score_accept}`, numeric: true },
    { header: "Score à étudier", cell: (p) => `≥ ${p.seuil_score_etude}`, numeric: true },
    {
      header: "Taux d'effort",
      cell: (p) => `≤ ${formatPourcent(p.seuil_taux_effort)}`,
      numeric: true,
    },
    { header: "Pénalité", cell: (p) => `${p.penalite_incident} points`, numeric: true },
    { header: "Créée le", cell: (p) => formatInstant(p.cree_le) },
    {
      header: "État",
      cell: (p) =>
        p.actif ? (
          <span className="text-good inline-flex items-center gap-1.5 font-semibold">
            <CircleCheck className="size-4" aria-hidden />
            Active
          </span>
        ) : (
          <Button
            variant="ghost"
            aria-label={`Activer la version ${p.version}`}
            onClick={() => setActivating(p)}
          >
            Activer
          </Button>
        ),
    },
  ];

  return (
    <>
      <PageHeader title="Paramètres de scoring">
        <Button variant="primary" disabled={!data} onClick={() => setCreating(true)}>
          Nouvelle version
        </Button>
      </PageHeader>
      <div className="grid gap-4">
        <StatusMessage>{notice}</StatusMessage>
        <ErrorMessage error={error} />
        {!data && !error && <Loading />}
        {data && (
          <Table
            caption="Versions des paramètres"
            columns={columns}
            rows={data}
            rowKey={(p) => p.id}
          />
        )}
      </div>
      <Dialog title="Nouvelle version" open={creating} onOpenChange={setCreating}>
        <VersionForm
          from={data?.find((p) => p.actif)}
          onSaved={(saved) => {
            setCreating(false);
            setNotice(`Version ${saved.version} créée. Activez-la pour l'appliquer.`);
          }}
        />
      </Dialog>
      <Dialog
        title={`Activer la version ${activating?.version ?? ""} ?`}
        description="Les prochaines évaluations l'utiliseront. Les évaluations passées ne changent pas."
        open={!!activating}
        onOpenChange={() => setActivating(null)}
      >
        <div className="grid gap-4">
          <ErrorMessage error={activate.error} />
          <div className="flex flex-wrap justify-end gap-2">
            <Button onClick={() => setActivating(null)}>Garder la version actuelle</Button>
            <Button
              variant="primary"
              pending={activate.isPending}
              onClick={() => activating && activate.mutate(activating)}
            >
              Activer la version
            </Button>
          </div>
        </div>
      </Dialog>
    </>
  );
}
