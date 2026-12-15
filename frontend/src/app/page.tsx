"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { ErrorMessage, Loading } from "@/components/ui/feedback";
import { accueil, useSession } from "@/lib/session";

/** Envoie chacun vers son écran de travail, ou vers la connexion. */
export default function Home() {
  const router = useRouter();
  const { data: user, error } = useSession();
  useEffect(() => {
    if (user !== undefined) router.replace(user ? accueil(user) : "/connexion");
  }, [router, user]);
  return <main className="p-6">{error ? <ErrorMessage error={error} /> : <Loading />}</main>;
}
