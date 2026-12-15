"use client";

import { useQuery } from "@tanstack/react-query";
import { Files, Timer, Wallet, type LucideIcon } from "lucide-react";

import { PageHeader } from "@/components/page-header";
import { Empty, ErrorMessage, Loading } from "@/components/ui/feedback";
import { Table, type Column } from "@/components/ui/table";
import { DecisionChart, type ChartRow } from "@/features/decision-chart";
import { api } from "@/lib/api";
import { formatDuree, formatNombre, formatXaf } from "@/lib/format";
import { DECISIONS_AUTO, STATUTS } from "@/lib/libelles";
import type { TableauDeBord } from "@/lib/types";

const columns = (first: string): Column<ChartRow>[] => [
  { header: first, cell: (r) => r.libelle },
  { header: "Demandes", cell: (r) => formatNombre(r.nombre), numeric: true },
  { header: "Montant", cell: (r) => formatXaf(r.montant), numeric: true },
];

/** Ordre métier fixe ; une catégorie sans demande vaut zéro. */
function complete(labels: Record<string, string>, rows: TableauDeBord["par_statut"]): ChartRow[] {
  return Object.entries(labels).map(([code, libelle]) => {
    const row = rows.find((r) => r.libelle === code);
    return { libelle, nombre: row?.nombre ?? 0, montant: row?.montant ?? 0 };
  });
}

function Figure({ icon: Icon, label, value }: { icon: LucideIcon; label: string; value: string }) {
  return (
    <div className="card p-6">
      <dt className="text-muted mb-3 flex items-center gap-3 text-sm">
        <Icon className="bg-tint text-accent size-10 rounded-full p-2.5" aria-hidden />
        {label}
      </dt>
      <dd className="font-display text-4xl font-medium tracking-tight">{value}</dd>
    </div>
  );
}

export default function TableauDeBordPage() {
  const { data, error } = useQuery({
    queryKey: ["demandes", "tableau-de-bord"],
    queryFn: () => api<TableauDeBord>("/tableau-de-bord"),
  });
  const decisions = complete(DECISIONS_AUTO, data?.par_decision ?? []);
  const statuts = complete(STATUTS, data?.par_statut ?? []).filter((r) => r.nombre > 0);
  const delai = data?.delai_moyen_secondes;

  return (
    <>
      <PageHeader title="Tableau de bord" />
      <ErrorMessage error={error} />
      {!data && !error && <Loading />}
      {data?.total_demandes === 0 && <Empty>Aucune demande dans le portefeuille.</Empty>}
      {!!data?.total_demandes && (
        <div className="grid gap-6">
          <dl className="grid gap-4 md:grid-cols-3">
            <Figure icon={Files} label="Demandes" value={formatNombre(data.total_demandes)} />
            <Figure icon={Wallet} label="Montant demandé" value={formatXaf(data.montant_total)} />
            <Figure
              icon={Timer}
              label="Délai moyen de traitement"
              value={typeof delai === "number" ? formatDuree(delai) : "Aucun dossier clos"}
            />
          </dl>
          <section className="card min-w-0 p-6">
            <h2 className="mb-4 text-2xl">Décisions automatiques</h2>
            <div className="grid items-center gap-6 *:min-w-0 lg:grid-cols-2">
              <DecisionChart rows={decisions} />
              <Table
                caption="Demandes par décision automatique"
                columns={columns("Décision")}
                rows={decisions}
                rowKey={(r) => r.libelle}
              />
            </div>
          </section>
          <section className="min-w-0">
            <h2 className="mb-3 text-2xl">Demandes par statut</h2>
            <Table
              caption="Demandes par statut"
              columns={columns("Statut")}
              rows={statuts}
              rowKey={(r) => r.libelle}
            />
          </section>
        </div>
      )}
    </>
  );
}
