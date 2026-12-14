"use client";

import { Button } from "@/components/ui/button";

export default function ErrorPage({ reset }: { reset: () => void }) {
  return (
    <main className="mx-auto max-w-xl px-4 py-20">
      <h1 className="mb-2 text-2xl font-bold">Cette page n&apos;a pas pu s&apos;afficher</h1>
      <p className="mb-6">Réessayez. Si le problème continue, prévenez votre administrateur.</p>
      <Button variant="primary" onClick={reset}>
        Réessayer
      </Button>
    </main>
  );
}
