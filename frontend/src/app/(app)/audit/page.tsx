"use client";

import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { PageHeader } from "@/components/page-header";
import { Pagination } from "@/components/pagination";
import { Empty, ErrorMessage, Loading } from "@/components/ui/feedback";
import { Input, Select } from "@/components/ui/field";
import { Table, type Column } from "@/components/ui/table";
import { api, query } from "@/lib/api";
import { formatInstant } from "@/lib/format";
import { ACTIONS, ENTITES } from "@/lib/libelles";
import type { Audit, Page } from "@/lib/types";

const label = (labels: Record<string, string>, code: string) => labels[code] ?? code;

const COLUMNS: Column<Audit>[] = [
  { header: "Date", cell: (a) => formatInstant(a.horodatage) },
  { header: "Acteur", cell: (a) => (a.acteur_id ? `n° ${a.acteur_id}` : "Anonyme") },
  { header: "Action", cell: (a) => label(ACTIONS, a.action) },
  {
    header: "Entité",
    cell: (a) => label(ENTITES, a.entite) + (a.entite_id ? ` n° ${a.entite_id}` : ""),
  },
  {
    header: "Détails",
    cell: (a) => (
      <code className="text-xs break-all">{a.details ? JSON.stringify(a.details) : ""}</code>
    ),
  },
];

const EMPTY = { action: "", entite: "", acteur_id: "", du: "", au: "" };

export default function AuditPage() {
  const [filters, setFilters] = useState(EMPTY);
  const [page, setPage] = useState(1);
  const { data, error } = useQuery({
    queryKey: ["audit", filters, page],
    queryFn: () => api<Page<Audit>>(`/audit${query({ ...filters, page })}`),
    placeholderData: keepPreviousData,
    staleTime: 0,
  });
  const field = (name: keyof typeof EMPTY) => ({
    value: filters[name],
    onChange: (event: { target: { value: string } }) => {
      const { value } = event.target;
      setFilters({ ...filters, [name]: name === "acteur_id" ? value.replace(/\D/g, "") : value });
      setPage(1);
    },
  });

  return (
    <>
      <PageHeader title="Journal d'audit" />
      <div className="grid gap-4">
        <div role="group" aria-label="Filtres" className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <Select label="Action" options={ACTIONS} placeholder="Toutes" {...field("action")} />
          <Select label="Entité" options={ENTITES} placeholder="Toutes" {...field("entite")} />
          <Input
            label="Numéro de l'acteur"
            inputMode="numeric"
            maxLength={9}
            {...field("acteur_id")}
          />
          <Input label="À partir du" type="date" {...field("du")} />
          <Input label="Jusqu'au" type="date" {...field("au")} />
        </div>
        <ErrorMessage error={error} />
        {!data && !error && <Loading />}
        {data?.total === 0 && <Empty>Aucune action ne correspond à ces filtres.</Empty>}
        {!!data?.total && (
          <div className="min-w-0">
            <Table
              caption="Actions journalisées"
              columns={COLUMNS}
              rows={data.elements}
              rowKey={(a) => a.id}
            />
            <Pagination data={data} onPage={setPage} />
          </div>
        )}
      </div>
    </>
  );
}
