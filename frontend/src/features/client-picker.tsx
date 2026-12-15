"use client";

import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { Pagination } from "@/components/pagination";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Empty, ErrorMessage, Loading } from "@/components/ui/feedback";
import { Input } from "@/components/ui/field";
import { SearchForm } from "@/features/search-form";
import { api, query } from "@/lib/api";
import type { Client, Page } from "@/lib/types";

type Choice = Pick<Client, "id" | "identifiant" | "nom">;
type Props = { value?: Choice; error?: string; onChange: (client: Choice) => void };

function Results({ onPick }: { onPick: (client: Client) => void }) {
  const [filter, setFilter] = useState({ q: "", page: 1, size: 8 });
  const { data, error } = useQuery({
    queryKey: ["clients", filter],
    queryFn: () => api<Page<Client>>(`/clients${query(filter)}`),
    placeholderData: keepPreviousData,
  });
  const available = data?.elements.filter((c) => !c.anonymise_le);
  return (
    <div className="grid gap-4">
      <SearchForm onSearch={(q) => setFilter({ ...filter, q, page: 1 })} />
      <ErrorMessage error={error} />
      {!data && !error && <Loading />}
      {available?.length === 0 && <Empty>Aucun client ne correspond à cette recherche.</Empty>}
      <ul className="divide-line divide-y">
        {available?.map((client) => (
          <li key={client.id}>
            <button
              type="button"
              className="hover:bg-tint w-full rounded-lg px-2 py-2.5 text-left"
              onClick={() => onPick(client)}
            >
              <span className="font-semibold">{client.identifiant}</span> {client.nom}
            </button>
          </li>
        ))}
      </ul>
      {!!data?.total && (
        <Pagination data={data} onPage={(page) => setFilter({ ...filter, page })} />
      )}
    </div>
  );
}

export function ClientPicker({ value, error, onChange }: Props) {
  const [open, setOpen] = useState(false);
  return (
    <div className="flex items-start gap-2">
      <div className="grow">
        <Input
          label="Client"
          readOnly
          value={value ? `${value.identifiant} - ${value.nom}` : ""}
          placeholder="Aucun client choisi"
          error={error}
        />
      </div>
      <Button className="mt-6" onClick={() => setOpen(true)}>
        Choisir un client
      </Button>
      <Dialog title="Choisir un client" open={open} onOpenChange={setOpen}>
        <Results
          onPick={(client) => {
            onChange(client);
            setOpen(false);
          }}
        />
      </Dialog>
    </div>
  );
}
