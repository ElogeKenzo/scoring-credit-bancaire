import Link from "next/link";

export default function NotFound() {
  return (
    <main className="mx-auto max-w-xl px-4 py-20">
      <h1 className="mb-2 text-2xl font-bold">Page introuvable</h1>
      <p className="mb-6">Cette adresse ne correspond à aucune page.</p>
      <Link href="/" className="text-primary font-semibold underline">
        Revenir à l&apos;accueil
      </Link>
    </main>
  );
}
