"use client";

import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { PageHeader } from "@/components/page-header";
import { Pagination } from "@/components/pagination";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Empty, ErrorMessage, Loading, StatusMessage } from "@/components/ui/feedback";
import { Table, type Column } from "@/components/ui/table";
import { ClientForm } from "@/features/client-form";
import { SearchForm } from "@/features/search-form";
import { api, query } from "@/lib/api";
import { formatDate, formatXaf } from "@/lib/format";
import { useRole } from "@/lib/session";
import type { Client, Page } from "@/lib/types";

export default function ClientsPage() {
  const role = useRole();
  const queries = useQueryClient();
  const [filter, setFilter] = useState({ q: "", page: 1 });
  const [editing, setEditing] = useState<Client | "nouveau" | null>(null);
  const [erasing, setErasing] = useState<Client | null>(null);
  const [notice, setNotice] = useState("");
  const { data, error } = useQuery({
    queryKey: ["clients", filter],
    queryFn: () => api<Page<Client>>(`/clients${query(filter)}`),
    placeholderData: keepPreviousData,
  });
  const erase = useMutation({
    mutationFn: (client: Client) =>
      api<Client>(`/clients/${client.id}/anonymiser`, { method: "POST" }),
    onSuccess: async () => {
      // Le nom apparaît aussi dans les demandes.
      await Promise.all(
        ["clients", "demandes"].map((key) => queries.invalidateQueries({ queryKey: [key] })),
      );
      setErasing(null);
      setNotice("Client anonymisé.");
    },
  });

  const columns: Column<Client>[] = [
    { header: "Identifiant", cell: (c) => c.identifiant },
    { header: "Nom", cell: (c) => c.nom },
    { header: "Naissance", cell: (c) => `${formatDate(c.date_naissance)} (${c.age} ans)` },
    { header: "Revenu mensuel", cell: (c) => formatXaf(c.revenu_mensuel), numeric: true },
    { header: "Charges mensuelles", cell: (c) => formatXaf(c.charges_mensuelles), numeric: true },
    { header: "Incidents", cell: (c) => c.incidents_paiement, numeric: true },
  ];
  if (role === "CONSEILLER" || role === "RESPONSABLE") {
    columns.push({
      header: "Action",
      cell: (c) =>
        c.anonymise_le ? (
          <span className="text-muted">Anonymisé</span>
        ) : role === "CONSEILLER" ? (
          <Button variant="ghost" aria-label={`Modifier ${c.nom}`} onClick={() => setEditing(c)}>
            Modifier
          </Button>
        ) : (
          <Button variant="ghost" aria-label={`Anonymiser ${c.nom}`} onClick={() => setErasing(c)}>
            Anonymiser
          </Button>
        ),
    });
  }

  return (
    <>
      <PageHeader title="Clients">
        {role === "CONSEILLER" && (
          <Button variant="primary" onClick={() => setEditing("nouveau")}>
            Nouveau client
          </Button>
        )}
      </PageHeader>
      <div className="grid gap-4">
        <SearchForm onSearch={(q) => setFilter({ q, page: 1 })} />
        <StatusMessage>{notice}</StatusMessage>
        <ErrorMessage error={error} />
        {!data && !error && <Loading />}
        {data?.total === 0 && (
          <Empty>
            {filter.q
              ? "Aucun client ne correspond à cette recherche."
              : "Aucun client enregistré."}
          </Empty>
        )}
        {!!data?.total && (
          <div className="min-w-0">
            <Table
              caption="Liste des clients"
              columns={columns}
              rows={data.elements}
              rowKey={(c) => c.id}
            />
            <Pagination data={data} onPage={(page) => setFilter({ ...filter, page })} />
          </div>
        )}
      </div>

      <Dialog
        title={editing === "nouveau" ? "Nouveau client" : "Modifier le client"}
        open={!!editing}
        onOpenChange={() => setEditing(null)}
      >
        {editing && (
          <ClientForm
            client={editing === "nouveau" ? undefined : editing}
            onSaved={(saved) => {
              setNotice(`Client ${saved.identifiant} enregistré.`);
              setEditing(null);
            }}
          />
        )}
      </Dialog>
      <Dialog
        title="Anonymiser ce client ?"
        description={`Le nom et l'identifiant de ${erasing?.nom ?? "ce client"} seront remplacés définitivement. Les évaluations sont conservées.`}
        open={!!erasing}
        onOpenChange={() => setErasing(null)}
      >
        <div className="grid gap-4">
          <ErrorMessage error={erase.error} />
          <div className="flex flex-wrap justify-end gap-2">
            <Button onClick={() => setErasing(null)}>Conserver</Button>
            <Button
              variant="danger"
              pending={erase.isPending}
              onClick={() => erasing && erase.mutate(erasing)}
            >
              Anonymiser définitivement
            </Button>
          </div>
        </div>
      </Dialog>
    </>
  );
}
