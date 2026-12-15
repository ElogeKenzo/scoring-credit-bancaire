"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";

import { Brand } from "@/components/brand";
import { ThemeToggle } from "@/components/theme-toggle";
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
    <div className="bg-hero flex min-h-dvh flex-col">
      <title>Connexion – Scoring de crédit</title>
      <header className="mx-auto flex w-full max-w-6xl items-center justify-between px-4 py-2">
        <Brand />
        <ThemeToggle />
      </header>
      <main className="grid grow place-items-center px-4 py-10">
        <div className="card shadow-primary/20 w-full max-w-md p-8 shadow-2xl">
          <h1 className="mb-2 text-3xl font-bold">Connexion</h1>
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
    </div>
  );
}
