"use client";

import { useQuery } from "@tanstack/react-query";
import { useParams } from "next/navigation";

import { PageHeader } from "@/components/page-header";
import { Empty, ErrorMessage, Loading } from "@/components/ui/feedback";
import { DemandeForm } from "@/features/demande-form";
import { api } from "@/lib/api";
import type { DemandeDetail } from "@/lib/types";

export default function ModifierDemandePage() {
  const { id } = useParams<{ id: string }>();
  const { data, error } = useQuery({
    queryKey: ["demandes", id],
    queryFn: () => api<DemandeDetail>(`/demandes/${id}`),
    staleTime: 0,
    // Un rechargement pendant la saisie changerait la version contrôlée à l'enregistrement.
    refetchOnWindowFocus: false,
  });
  return (
    <>
      <PageHeader title={data ? `Modifier la demande ${data.reference}` : "Modifier la demande"} />
      <ErrorMessage error={error} />
      {!data && !error && <Loading />}
      {data &&
        (data.statut === "BROUILLON" ? (
          <DemandeForm key={data.version} demande={data} />
        ) : (
          <Empty>Cette demande est déjà soumise et ne peut plus être modifiée.</Empty>
        ))}
    </>
  );
}
