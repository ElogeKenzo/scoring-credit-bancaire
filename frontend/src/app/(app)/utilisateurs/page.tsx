"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { useForm } from "react-hook-form";
import type { z } from "zod";

import { PageHeader } from "@/components/page-header";
import { Pagination } from "@/components/pagination";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { ErrorMessage, Loading, StatusMessage } from "@/components/ui/feedback";
import { Input, Select } from "@/components/ui/field";
import { Table, type Column } from "@/components/ui/table";
import { api, query } from "@/lib/api";
import { applyApiError } from "@/lib/forms";
import { ROLES } from "@/lib/libelles";
import { useSession } from "@/lib/session";
import type { Page, Role, Utilisateur } from "@/lib/types";
import { motDePasseSchema, utilisateurSchema } from "@/lib/validation";

const PASSWORD_HINT = "12 caractères au minimum.";
type Saved = { onSaved: (message: string) => void };

function CreateForm({ onSaved }: Saved) {
  const queries = useQueryClient();
  const [rejection, setRejection] = useState<Error | null>(null);
  const { register, handleSubmit, setError, formState } = useForm({
    resolver: zodResolver(utilisateurSchema),
    defaultValues: {
      email: "",
      nom: "",
      role: "CONSEILLER" as Role,
      agence_code: "",
      mot_de_passe: "",
    },
  });
  const save = useMutation({
    mutationFn: (v: z.output<typeof utilisateurSchema>) =>
      api<Utilisateur>("/utilisateurs", {
        method: "POST",
        body: { ...v, agence_code: v.agence_code || null },
      }),
    onMutate: () => setRejection(null),
    onSuccess: async (saved) => {
      await queries.invalidateQueries({ queryKey: ["utilisateurs"] });
      onSaved(`Compte de ${saved.nom} créé.`);
    },
    onError: (error) =>
      setRejection(applyApiError(error, Object.keys(utilisateurSchema.shape), setError)),
  });
  const { errors } = formState;
  return (
    <form noValidate className="grid gap-4" onSubmit={handleSubmit((v) => save.mutate(v))}>
      <Input
        label="Nom complet"
        autoComplete="off"
        error={errors.nom?.message}
        {...register("nom")}
      />
      <Input
        label="Adresse e-mail"
        type="email"
        autoComplete="off"
        error={errors.email?.message}
        {...register("email")}
      />
      <div className="grid gap-4 sm:grid-cols-2">
        <Select label="Rôle" options={ROLES} error={errors.role?.message} {...register("role")} />
        <Input
          label="Code de l'agence"
          hint="Facultatif pour un administrateur ou un auditeur."
          error={errors.agence_code?.message}
          {...register("agence_code")}
        />
      </div>
      <Input
        label="Mot de passe initial"
        type="password"
        autoComplete="new-password"
        hint={PASSWORD_HINT}
        error={errors.mot_de_passe?.message}
        {...register("mot_de_passe")}
      />
      <ErrorMessage error={rejection} />
      <div className="flex justify-end">
        <Button type="submit" variant="primary" pending={save.isPending}>
          Créer le compte
        </Button>
      </div>
    </form>
  );
}

function PasswordForm({ user, onSaved }: Saved & { user: Utilisateur }) {
  const { register, handleSubmit, formState } = useForm({
    resolver: zodResolver(motDePasseSchema),
    defaultValues: { mot_de_passe: "" },
  });
  const save = useMutation({
    mutationFn: (body: z.output<typeof motDePasseSchema>) =>
      api(`/utilisateurs/${user.id}`, { method: "PATCH", body }),
    onSuccess: () => onSaved(`Mot de passe de ${user.nom} réinitialisé.`),
  });
  return (
    <form noValidate className="grid gap-4" onSubmit={handleSubmit((v) => save.mutate(v))}>
      <Input
        label="Nouveau mot de passe"
        type="password"
        autoComplete="new-password"
        hint={PASSWORD_HINT}
        error={formState.errors.mot_de_passe?.message}
        {...register("mot_de_passe")}
      />
      <ErrorMessage error={save.error} />
      <div className="flex justify-end">
        <Button type="submit" variant="primary" pending={save.isPending}>
          Réinitialiser le mot de passe
        </Button>
      </div>
    </form>
  );
}

export default function UtilisateursPage() {
  const queries = useQueryClient();
  const me = useSession().data;
  const [page, setPage] = useState(1);
  const [creating, setCreating] = useState(false);
  const [resetting, setResetting] = useState<Utilisateur | null>(null);
  const [notice, setNotice] = useState("");
  const { data, error } = useQuery({
    queryKey: ["utilisateurs", page],
    queryFn: () => api<Page<Utilisateur>>(`/utilisateurs${query({ page })}`),
    placeholderData: keepPreviousData,
  });
  const toggle = useMutation({
    mutationFn: (u: Utilisateur) =>
      api<Utilisateur>(`/utilisateurs/${u.id}`, { method: "PATCH", body: { actif: !u.actif } }),
    onSuccess: async (saved) => {
      await queries.invalidateQueries({ queryKey: ["utilisateurs"] });
      setNotice(`Compte de ${saved.nom} ${saved.actif ? "réactivé" : "désactivé"}.`);
    },
  });
  const done = (message: string) => {
    setNotice(message);
    setCreating(false);
    setResetting(null);
  };

  const columns: Column<Utilisateur>[] = [
    { header: "Nom", cell: (u) => u.nom },
    { header: "Adresse e-mail", cell: (u) => u.email },
    { header: "Rôle", cell: (u) => ROLES[u.role] },
    { header: "Agence", cell: (u) => u.agence_nom ?? "Toutes" },
    { header: "État", cell: (u) => (u.actif ? "Actif" : "Désactivé") },
    {
      header: "Actions",
      cell: (u) => (
        <div className="flex gap-2">
          <Button
            variant="ghost"
            aria-label={`Réinitialiser le mot de passe de ${u.nom}`}
            onClick={() => setResetting(u)}
          >
            Réinitialiser
          </Button>
          {u.id !== me?.id && (
            <Button
              variant="ghost"
              aria-label={`${u.actif ? "Désactiver" : "Réactiver"} le compte de ${u.nom}`}
              pending={toggle.isPending}
              onClick={() => toggle.mutate(u)}
            >
              {u.actif ? "Désactiver" : "Réactiver"}
            </Button>
          )}
        </div>
      ),
    },
  ];

  return (
    <>
      <PageHeader title="Utilisateurs">
        <Button variant="primary" onClick={() => setCreating(true)}>
          Nouveau compte
        </Button>
      </PageHeader>
      <div className="grid gap-4">
        <StatusMessage>{notice}</StatusMessage>
        <ErrorMessage error={error ?? toggle.error} />
        {!data && !error && <Loading />}
        {data && (
          <div className="min-w-0">
            <Table
              caption="Comptes utilisateurs"
              columns={columns}
              rows={data.elements}
              rowKey={(u) => u.id}
            />
            <Pagination data={data} onPage={setPage} />
          </div>
        )}
      </div>
      <Dialog title="Nouveau compte" open={creating} onOpenChange={setCreating}>
        <CreateForm onSaved={done} />
      </Dialog>
      <Dialog
        title={`Mot de passe de ${resetting?.nom ?? ""}`}
        open={!!resetting}
        onOpenChange={() => setResetting(null)}
      >
        {resetting && <PasswordForm user={resetting} onSaved={done} />}
      </Dialog>
    </>
  );
}
