"use client";

import { keepPreviousData, useMutation, useQuery } from "@tanstack/react-query";
import { Download } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { Suspense } from "react";

import { Badge } from "@/components/badges";
import { PageHeader } from "@/components/page-header";
import { Pagination } from "@/components/pagination";
import { Button } from "@/components/ui/button";
import { Empty, ErrorMessage, Loading } from "@/components/ui/feedback";
import { Input, Select } from "@/components/ui/field";
import { Table, type Column } from "@/components/ui/table";
import { api, download, query } from "@/lib/api";
import { formatJour, formatXaf } from "@/lib/format";
import { STATUTS, TYPES_CREDIT } from "@/lib/libelles";
import { useRole } from "@/lib/session";
import type { Demande, Page } from "@/lib/types";

const COLUMNS: Column<Demande>[] = [
  {
    header: "Référence",
    cell: (d) => (
      <Link href={`/demandes/${d.id}`} className="text-primary font-semibold underline">
        {d.reference}
      </Link>
    ),
  },
  { header: "Client", cell: (d) => d.client.nom },
  { header: "Type", cell: (d) => TYPES_CREDIT[d.type_credit] },
  { header: "Montant", cell: (d) => formatXaf(d.montant), numeric: true },
  { header: "Durée", cell: (d) => `${d.duree_mois} mois`, numeric: true },
  { header: "Créée le", cell: (d) => formatJour(d.cree_le) },
  { header: "Statut", cell: (d) => <Badge value={d.statut} /> },
];

/** Les filtres vivent dans l'adresse : le retour depuis une demande les retrouve. */
function Portefeuille() {
  const role = useRole();
  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();
  const filters = {
    statut: params.get("statut") ?? "",
    type_credit: params.get("type_credit") ?? "",
    du: params.get("du") ?? "",
    au: params.get("au") ?? "",
  };
  const page = Number(params.get("page") ?? 1);
  const update = (changes: Partial<typeof filters> & { page?: number }) =>
    router.replace(pathname + query({ ...filters, ...changes }), { scroll: false });

  const { data, error } = useQuery({
    queryKey: ["demandes", filters, page],
    queryFn: () => api<Page<Demande>>(`/demandes${query({ ...filters, page })}`),
    placeholderData: keepPreviousData,
  });
  const exportCsv = useMutation({
    mutationFn: () => download(`/exports/demandes.csv${query(filters)}`, "demandes.csv"),
  });
  const filtered = Object.values(filters).some(Boolean);

  return (
    <>
      <PageHeader title="Demandes">
        {role === "CONSEILLER" && (
          <Button variant="primary" asChild>
            <Link href="/demandes/nouvelle">Nouvelle demande</Link>
          </Button>
        )}
        {role === "RESPONSABLE" && (
          <Button pending={exportCsv.isPending} onClick={() => exportCsv.mutate()}>
            <Download aria-hidden />
            Exporter en CSV
          </Button>
        )}
      </PageHeader>
      <div className="grid gap-4">
        <div role="group" aria-label="Filtres" className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <Select
            label="Statut"
            options={STATUTS}
            placeholder="Tous"
            value={filters.statut}
            onChange={(e) => update({ statut: e.target.value })}
          />
          <Select
            label="Type"
            options={TYPES_CREDIT}
            placeholder="Tous"
            value={filters.type_credit}
            onChange={(e) => update({ type_credit: e.target.value })}
          />
          <Input
            label="Créée à partir du"
            type="date"
            value={filters.du}
            onChange={(e) => update({ du: e.target.value })}
          />
          <Input
            label="Créée jusqu'au"
            type="date"
            value={filters.au}
            onChange={(e) => update({ au: e.target.value })}
          />
        </div>
        <ErrorMessage error={error ?? exportCsv.error} />
        {!data && !error && <Loading />}
        {data?.total === 0 && (
          <Empty>
            {filtered
              ? "Aucune demande ne correspond à ces filtres."
              : "Aucune demande enregistrée."}
          </Empty>
        )}
        {!!data?.total && (
          <div className="min-w-0">
            <Table
              caption="Portefeuille des demandes"
              columns={COLUMNS}
              rows={data.elements}
              rowKey={(d) => d.id}
            />
            <Pagination data={data} onPage={(next) => update({ page: next })} />
          </div>
        )}
      </div>
    </>
  );
}

export default function DemandesPage() {
  return (
    <Suspense fallback={<Loading />}>
      <Portefeuille />
    </Suspense>
  );
}
