"use client";

import { ArrowRight, History, ListChecks, Zap } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { Brand } from "@/components/brand";
import { ThemeToggle } from "@/components/theme-toggle";
import { Button } from "@/components/ui/button";
import { EvaluationResult } from "@/features/evaluation";
import { ROLES } from "@/lib/libelles";
import { accueil, useSession } from "@/lib/session";
import type { Evaluation, Role } from "@/lib/types";

const ATOUTS = [
  [
    Zap,
    "Résultat immédiat",
    "Score, mensualité et taux d'effort sont calculés dès la soumission de la demande.",
  ],
  [
    ListChecks,
    "Décision expliquée",
    "Chaque résultat affiche ses motifs : la valeur obtenue face au seuil appliqué.",
  ],
  [
    History,
    "Historique conservé",
    "Chaque évaluation garde ses données et la version des règles. Elle ne peut plus être modifiée.",
  ],
] as const;

const MISSIONS: Record<Role, string> = {
  CONSEILLER: "Enregistre les clients, saisit les demandes et simule un crédit.",
  ANALYSTE: "Tranche les dossiers à étudier, avec un motif obligatoire.",
  RESPONSABLE: "Suit le portefeuille de l'agence et l'exporte.",
  ADMIN: "Gère les comptes et les versions des règles de scoring.",
  AUDITEUR: "Consulte les demandes et le journal d'audit, sans rien modifier.",
};

/** Demande D001 du jeu de référence (Annexe E), client fictif. */
const EXEMPLE: Evaluation = {
  version_regles: 1,
  ratio_endettement_pct: 18,
  score: 82,
  mensualite: 91829,
  taux_effort_pct: 33,
  decision_auto: "ACCEPTEE",
  motifs: ["Score 82 ≥ 60", "Taux d'effort 33 % ≤ 40 %"],
};

const LIENS = [
  ["#atouts", "Atouts"],
  ["#exemple", "Exemple"],
  ["#roles", "Rôles"],
] as const;

/** Page d'accueil ; une personne déjà connectée va droit à son écran de travail. */
export default function Home() {
  const router = useRouter();
  const { data: user } = useSession();
  useEffect(() => {
    if (user) router.replace(accueil(user));
  }, [router, user]);

  return (
    <>
      <header className="bg-page/80 border-line sticky top-0 z-10 border-b backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl items-center gap-3 px-4 py-2">
          <Brand />
          <nav aria-label="Sections de la page" className="mx-auto hidden md:block">
            <ul className="flex gap-8">
              {LIENS.map(([href, label]) => (
                <li key={href}>
                  <a
                    href={href}
                    className="text-muted hover:text-ink py-3 font-medium transition-colors"
                  >
                    {label}
                  </a>
                </li>
              ))}
            </ul>
          </nav>
          <div className="ml-auto flex items-center gap-3 md:ml-0">
            <ThemeToggle />
            <Button asChild className="bg-ink text-page hover:bg-ink/85 border-transparent">
              <Link href="/connexion">Connexion</Link>
            </Button>
          </div>
        </div>
      </header>

      <main>
        <section className="bg-hero px-4 pt-20 pb-24 text-center md:pt-32 md:pb-36">
          <p className="border-accent bg-tint mb-8 inline-flex items-center gap-2.5 rounded-full border px-4 py-1.5 text-sm">
            <ListChecks className="text-accent size-4" aria-hidden />
            Des règles de scoring fixes et versionnées
          </p>
          <h1 className="mx-auto max-w-4xl text-4xl leading-tight font-extrabold md:text-6xl md:leading-[1.1]">
            Analysez le risque crédit{" "}
            <span className="text-gradient">avec des règles claires.</span>
          </h1>
          <p className="text-muted mx-auto mt-6 max-w-2xl text-lg text-pretty md:text-xl">
            Saisissez une demande : l&apos;application calcule le score, la mensualité et le taux
            d&apos;effort, puis explique sa décision. Les dossiers limites reviennent à un analyste.
          </p>
          <div className="mt-10 flex flex-wrap justify-center gap-3">
            <Button asChild variant="primary" className="rounded-xl px-8 py-3.5 text-base">
              <Link href="/connexion">
                Accéder à l&apos;application
                <ArrowRight aria-hidden />
              </Link>
            </Button>
            <Button asChild className="rounded-xl px-8 py-3.5 text-base">
              <a href="#exemple">Voir un exemple</a>
            </Button>
          </div>
        </section>

        <section id="atouts" className="mx-auto max-w-6xl px-4 py-16 md:py-20">
          <h2 className="mb-10 text-center text-3xl font-bold md:text-4xl">
            Une réponse que vous pouvez justifier
          </h2>
          <ul className="grid gap-6 md:grid-cols-3">
            {ATOUTS.map(([Icon, titre, texte]) => (
              <li
                key={titre}
                className="card hover:border-accent p-7 transition hover:-translate-y-1"
              >
                <Icon className="bg-tint text-accent mb-5 size-12 rounded-xl p-3" aria-hidden />
                <h3 className="mb-2 text-lg font-semibold">{titre}</h3>
                <p className="text-muted">{texte}</p>
              </li>
            ))}
          </ul>
        </section>

        <section
          id="exemple"
          className="mx-auto grid max-w-6xl items-center gap-10 px-4 py-16 md:grid-cols-2 md:py-20"
        >
          <div>
            <h2 className="mb-4 text-3xl font-bold md:text-4xl">
              Un dossier, de la saisie au motif
            </h2>
            <p className="text-muted mb-6 text-lg">
              Un client fictif gagne 650&nbsp;000&nbsp;XAF par mois et en dépense 120&nbsp;000. Il
              demande 2&nbsp;000&nbsp;000&nbsp;XAF sur 24 mois, au taux annuel de 9,5&nbsp;%.
            </p>
            <p className="text-muted text-lg">
              Son score dépasse 60 et son taux d&apos;effort reste sous 40&nbsp;% : la demande est
              acceptée, et les deux motifs sont affichés.
            </p>
          </div>
          <div className="card shadow-primary/20 p-6 shadow-2xl md:p-8">
            <EvaluationResult evaluation={EXEMPLE} />
          </div>
        </section>

        <section id="roles" className="mx-auto max-w-6xl px-4 py-16 md:py-20">
          <h2 className="mb-10 text-center text-3xl font-bold md:text-4xl">
            Chacun son espace de travail
          </h2>
          <dl className="card divide-line divide-y px-6 md:px-8">
            {(Object.keys(MISSIONS) as Role[]).map((role) => (
              <div key={role} className="grid gap-1 py-5 md:grid-cols-[16rem_1fr] md:gap-6">
                <dt className="font-display font-semibold">{ROLES[role]}</dt>
                <dd className="text-muted">{MISSIONS[role]}</dd>
              </div>
            ))}
          </dl>
        </section>
      </main>

      <footer className="border-line text-muted border-t px-4 py-8 text-center text-sm">
        Scoring de crédit bancaire. Accès réservé aux agences.
      </footer>
    </>
  );
}
