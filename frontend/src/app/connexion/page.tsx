"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";

import { Button } from "@/components/ui/button";
import { ErrorMessage } from "@/components/ui/feedback";
import { Input } from "@/components/ui/field";
import { api } from "@/lib/api";
import { accueil, useSetSession } from "@/lib/session";
import type { Utilisateur } from "@/lib/types";
import { connexionSchema } from "@/lib/validation";

export default function ConnexionPage() {
  const router = useRouter();
  const setSession = useSetSession();
  const { register, handleSubmit, formState } = useForm({ resolver: zodResolver(connexionSchema) });
  const login = useMutation({
    mutationFn: (body: object) => api<Utilisateur>("/auth/login", { method: "POST", body }),
    onSuccess: (user) => {
      setSession(user);
      router.replace(accueil(user));
    },
  });
  const { errors } = formState;

  return (
    <main className="grid min-h-dvh place-items-center px-4 py-10">
      <title>Connexion – Scoring de crédit</title>
      <div className="bg-surface border-line w-full max-w-sm rounded-lg border p-8">
        <h1 className="mb-1 text-2xl font-bold">Scoring de crédit</h1>
        <p className="text-muted mb-6">Connectez-vous avec votre compte professionnel.</p>
        {/* method="post" : sans JavaScript, le mot de passe n'irait jamais dans l'adresse. */}
        <form
          method="post"
          noValidate
          className="grid gap-4"
          onSubmit={handleSubmit((values) => login.mutate(values))}
        >
          <Input
            label="Adresse e-mail"
            type="email"
            autoComplete="username"
            error={errors.email?.message}
            {...register("email")}
          />
          <Input
            label="Mot de passe"
            type="password"
            autoComplete="current-password"
            error={errors.mot_de_passe?.message}
            {...register("mot_de_passe")}
          />
          <ErrorMessage error={login.error} />
          <Button type="submit" variant="primary" pending={login.isPending}>
            Se connecter
          </Button>
        </form>
      </div>
    </main>
  );
}
