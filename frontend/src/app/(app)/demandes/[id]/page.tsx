"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useState, type ReactNode } from "react";

import { Badge } from "@/components/badges";
import { PageHeader } from "@/components/page-header";
import { Button } from "@/components/ui/button";
import { ErrorMessage, Loading, StatusMessage } from "@/components/ui/feedback";
import { Table, type Column } from "@/components/ui/table";
import { EvaluationResult } from "@/features/evaluation";
import { MotifForm } from "@/features/motif-form";
import { api } from "@/lib/api";
import { formatInstant, formatPourcent, formatXaf } from "@/lib/format";
import { DECISIONS_ANALYSTE, STATUTS, TYPES_CREDIT } from "@/lib/libelles";
import { useSession } from "@/lib/session";
import type { DemandeDetail, EvaluationHistorique } from "@/lib/types";

const COLUMNS: Column<EvaluationHistorique>[] = [
  { header: "Date", cell: (e) => formatInstant(e.calcule_le) },
  { header: "Règles", cell: (e) => `Version ${e.version_regles}` },
  { header: "Score", cell: (e) => e.score, numeric: true },
  { header: "Mensualité", cell: (e) => formatXaf(e.mensualite), numeric: true },
  { header: "Taux d'effort", cell: (e) => formatPourcent(e.taux_effort_pct), numeric: true },
  { header: "Décision", cell: (e) => <Badge value={e.decision_auto} /> },
  { header: "Motifs", cell: (e) => e.motifs.join(" ; ") },
];

function Section({ title, id, children }: { title: string; id?: string; children: ReactNode }) {
  return (
    <section id={id} className="bg-surface border-line min-w-0 rounded-lg border p-6">
      <h2 className="mb-4 text-lg font-bold">{title}</h2>
      {children}
    </section>
  );
}

function Fact({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex justify-between gap-4 py-2">
      <dt>{label}</dt>
      <dd className="text-right font-semibold tabular-nums">{children}</dd>
    </div>
  );
}

export default function DemandePage() {
  const { id } = useParams<{ id: string }>();
  const queries = useQueryClient();
  const user = useSession().data;
  const [notice, setNotice] = useState("");
  const { data: demande, error } = useQuery({
    queryKey: ["demandes", id],
    queryFn: () => api<DemandeDetail>(`/demandes/${id}`),
  });
  const evaluations = useQuery({
    queryKey: ["demandes", id, "evaluations"],
    queryFn: () => api<EvaluationHistorique[]>(`/demandes/${id}/evaluations`),
  });
  const submit = useMutation({
    mutationFn: () => api(`/demandes/${id}/soumettre`, { method: "POST" }),
    onSettled: () => queries.invalidateQueries({ queryKey: ["demandes"] }),
  });

  if (!demande) {
    return (
      <>
        <PageHeader title="Demande" />
        {error ? <ErrorMessage error={error} /> : <Loading />}
      </>
    );
  }

  const latest = evaluations.data?.at(-1);
  const isConseiller = user?.role === "CONSEILLER";
  const isCreator = demande.cree_par === user?.id;
  const canDecide =
    (user?.role === "ANALYSTE" || user?.role === "RESPONSABLE") && demande.statut === "EN_ETUDE";

  return (
    <>
      <PageHeader title={`Demande ${demande.reference}`}>
        {latest && (
          <Button asChild>
            <a href="#historique">Historique</a>
          </Button>
        )}
        <Button asChild>
          <Link href="/demandes">Retour au portefeuille</Link>
        </Button>
      </PageHeader>
      <div className="grid gap-6">
        <StatusMessage>{notice}</StatusMessage>
        <ErrorMessage error={evaluations.error ?? submit.error} />
        <div className="grid items-start gap-6 lg:grid-cols-2">
          <Section title="Crédit demandé">
            <dl className="divide-line divide-y">
              <Fact label="Client">{`${demande.client.identifiant} - ${demande.client.nom}`}</Fact>
              <Fact label="Type">{TYPES_CREDIT[demande.type_credit]}</Fact>
              <Fact label="Montant">{formatXaf(demande.montant)}</Fact>
              <Fact label="Durée">{demande.duree_mois} mois</Fact>
              <Fact label="Taux annuel">{formatPourcent(demande.taux_annuel)}</Fact>
              <Fact label="Créée le">{formatInstant(demande.cree_le)}</Fact>
              <Fact label="Statut">
                <Badge value={demande.statut} />
              </Fact>
            </dl>
            {isConseiller && demande.statut === "BROUILLON" && (
              <div className="mt-5 flex flex-wrap gap-2">
                <Button
                  variant="primary"
                  pending={submit.isPending}
                  onClick={() => submit.mutate()}
                >
                  Soumettre et évaluer
                </Button>
                <Button asChild>
                  <Link href={`/demandes/${id}/modifier`}>Modifier</Link>
                </Button>
              </div>
            )}
          </Section>
          {latest && (
            <Section title="Résultat d'évaluation">
              <EvaluationResult evaluation={latest} />
            </Section>
          )}
        </div>

        {canDecide && isCreator && (
          <p className="bg-warn-tint text-warn rounded-md px-4 py-3">
            Vous avez créé cette demande : une autre personne doit rendre la décision.
          </p>
        )}
        {canDecide && !isCreator && (
          <Section title="Rendre une décision">
            <MotifForm demande={demande} kind="decision" onDone={setNotice} />
          </Section>
        )}
        {isConseiller && demande.contestable && (
          <Section title="Contester le rejet">
            <MotifForm demande={demande} kind="contester" onDone={setNotice} />
          </Section>
        )}

        {demande.decisions.length > 0 && (
          <Section title="Décisions de l'analyste">
            <ul className="divide-line divide-y">
              {demande.decisions.map((d) => (
                <li key={d.decide_le} className="py-2">
                  <p>
                    <strong>{DECISIONS_ANALYSTE[d.decision]}</strong>{" "}
                    <span className="text-muted">le {formatInstant(d.decide_le)}</span>
                  </p>
                  <p className="break-words whitespace-pre-line">{d.motif}</p>
                </li>
              ))}
            </ul>
          </Section>
        )}

        <Section title="Historique" id="historique">
          <div className="grid gap-5">
            {!!evaluations.data?.length && (
              <Table
                caption="Évaluations successives"
                columns={COLUMNS}
                rows={evaluations.data}
                rowKey={(e) => e.id}
              />
            )}
            <ol className="grid gap-2">
              {demande.historique.map((h, index) => (
                <li key={index} className="flex gap-4">
                  <time dateTime={h.change_le} className="text-muted shrink-0 tabular-nums">
                    {formatInstant(h.change_le)}
                  </time>
                  {STATUTS[h.nouveau_statut]}
                </li>
              ))}
            </ol>
          </div>
        </Section>
      </div>
    </>
  );
}
