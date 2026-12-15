"use client";

import { ArrowRight, ArrowUpRight, History, ListChecks, Pause, Play, Zap } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { Brand } from "@/components/brand";
import { Orbit } from "@/components/orbit";
import { ThemeToggle } from "@/components/theme-toggle";
import { Button } from "@/components/ui/button";
import { EvaluationResult } from "@/features/evaluation";
import { ROLES } from "@/lib/libelles";
import { accueil, useSession } from "@/lib/session";
import type { Evaluation, Role } from "@/lib/types";

const ATOUTS = [
  [
    Zap,
    "bg-[#c8ee72]",
    "Résultat immédiat",
    "Score, mensualité et taux d'effort sont calculés dès la soumission de la demande.",
  ],
  [
    ListChecks,
    "bg-[#c3b0ff]",
    "Décision expliquée",
    "Chaque résultat affiche ses motifs : la valeur obtenue face au seuil appliqué.",
  ],
  [
    History,
    "bg-[#ffb77c]",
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

/** Sceau tournant, purement décoratif. */
function Sceau() {
  return (
    <svg
      viewBox="0 0 90 90"
      className="absolute top-24 right-[6%] hidden size-24 xl:block"
      aria-hidden
    >
      <path id="sceau" d="M45 45m-36 0a36 36 0 1 1 72 0a36 36 0 1 1 -72 0" fill="none" />
      <text className="orbit-sceau fill-ink text-[8.6px] font-semibold">
        <textPath href="#sceau" textLength="222">
          RÈGLES FIXES • RÈGLES VERSIONNÉES •
        </textPath>
      </text>
      <path
        transform="translate(45 45)"
        className="fill-ink"
        d="M0-15C1-4 3-1.6 13 0C3 1.6 1 4 0 15C-1 4-3 1.6-13 0C-3-1.6-1-4 0-15Z"
      />
    </svg>
  );
}

/** Page d'accueil ; une personne déjà connectée va droit à son écran de travail. */
export default function Home() {
  const router = useRouter();
  const { data: user } = useSession();
  const [pause, setPause] = useState(false);
  useEffect(() => {
    if (user) router.replace(accueil(user));
  }, [router, user]);

  return (
    <>
      <header className="bg-page/80 sticky top-0 z-10 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl items-center gap-3 px-4 py-2 md:grid md:grid-cols-[1fr_auto_1fr] md:px-8">
          <Brand />
          <nav aria-label="Sections de la page" className="hidden md:block">
            <ul className="border-line flex rounded-full border p-1 shadow-xs">
              {LIENS.map(([href, label]) => (
                <li key={href}>
                  <a
                    href={href}
                    className="hover:bg-tint block rounded-full px-5 py-1.5 text-sm font-medium transition-colors"
                  >
                    {label}
                  </a>
                </li>
              ))}
            </ul>
          </nav>
          <div className="ml-auto flex items-center gap-3">
            <ThemeToggle />
            <Button asChild variant="primary">
              <Link href="/connexion">
                Connexion
                <ArrowUpRight aria-hidden />
              </Link>
            </Button>
          </div>
        </div>
      </header>

      <main>
        <section
          data-pause={pause}
          className="relative mx-auto max-w-[90rem] overflow-hidden pt-12 pb-14 text-center md:pb-0 md:pt-16"
        >
          <h1 className="orbit-entree px-4 text-[clamp(2.75rem,7.2vw,6.5rem)] leading-[0.92] tracking-[-0.055em]">
            Analysez le risque crédit{" "}
            <em className="block font-normal">avec des règles claires.</em>
          </h1>
          <p className="orbit-entree text-muted mx-auto mt-6 max-w-xl px-4 text-pretty [animation-delay:150ms]">
            L&apos;application calcule le score, la mensualité et le taux d&apos;effort, puis
            explique sa décision. Les dossiers limites reviennent à un analyste.
          </p>
          <div className="orbit-entree mt-7 flex flex-wrap justify-center gap-3 px-4 [animation-delay:250ms]">
            <Button asChild variant="primary" className="px-7 py-3 text-base">
              <Link href="/connexion">
                Accéder à l&apos;application
                <ArrowRight aria-hidden />
              </Link>
            </Button>
            <Button asChild className="px-7 py-3 text-base">
              <a href="#exemple">Voir un exemple</a>
            </Button>
          </div>

          <div className="orbit-entree mt-8 [animation-delay:350ms]">
            <Orbit />
          </div>

          <div className="absolute top-[20rem] left-[6%] hidden -rotate-6 xl:block">
            <div className="orbit-flotte card shadow-float w-52 p-7 text-left">
              <Zap className="bg-tint mb-4 size-9 rounded-full p-2.5" aria-hidden />
              <p className="leading-tight font-medium">Réponse immédiate</p>
              <p className="text-muted mt-2 text-sm">Dès la soumission de la demande.</p>
            </div>
          </div>
          <div className="absolute top-[25rem] right-[6%] hidden rotate-[8deg] xl:block">
            <div className="orbit-flotte card shadow-float w-52 p-7 text-left [animation-delay:-3s]">
              <ListChecks className="bg-tint mb-4 size-9 rounded-full p-2.5" aria-hidden />
              <p className="leading-tight font-medium">Décision expliquée</p>
              <p className="text-muted mt-2 text-sm">La valeur obtenue face au seuil.</p>
            </div>
          </div>
          <Sceau />

          <button
            type="button"
            onClick={() => setPause(!pause)}
            className="text-muted hover:text-ink bg-page border-field absolute right-4 bottom-4 flex items-center gap-2 rounded-full border px-3.5 py-1.5 text-sm motion-reduce:hidden md:right-8"
          >
            {pause ? (
              <Play className="size-3.5" aria-hidden />
            ) : (
              <Pause className="size-3.5" aria-hidden />
            )}
            {pause ? "Relancer l'animation" : "Arrêter l'animation"}
          </button>
        </section>

        <section id="atouts" className="mx-auto max-w-6xl px-4 py-16 md:py-20">
          <h2 className="mb-10 text-center text-4xl md:text-6xl">
            Une réponse que vous pouvez justifier
          </h2>
          <ul className="grid gap-6 md:grid-cols-3">
            {ATOUTS.map(([Icon, fond, titre, texte]) => (
              <li key={titre} className="card p-8">
                <Icon
                  className={`mb-6 size-11 rounded-xl p-2.5 text-[#141414] ${fond}`}
                  aria-hidden
                />
                <h3 className="mb-2 text-2xl">{titre}</h3>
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
            <h2 className="mb-5 text-4xl md:text-6xl">Un dossier, de la saisie au motif</h2>
            <p className="text-muted mb-6 text-lg">
              Un client fictif gagne 650&nbsp;000&nbsp;XAF par mois et en dépense 120&nbsp;000. Il
              demande 2&nbsp;000&nbsp;000&nbsp;XAF sur 24 mois, au taux annuel de 9,5&nbsp;%.
            </p>
            <p className="text-muted text-lg">
              Son score dépasse 60 et son taux d&apos;effort reste sous 40&nbsp;% : la demande est
              acceptée, et les deux motifs sont affichés.
            </p>
          </div>
          <div className="card shadow-float p-6 md:p-8">
            <EvaluationResult evaluation={EXEMPLE} />
          </div>
        </section>

        <section id="roles" className="mx-auto max-w-6xl px-4 py-16 md:py-20">
          <h2 className="mb-10 text-center text-4xl md:text-6xl">Chacun son espace de travail</h2>
          <dl className="card divide-line divide-y px-6 md:px-8">
            {(Object.keys(MISSIONS) as Role[]).map((role) => (
              <div key={role} className="grid gap-1 py-5 md:grid-cols-[16rem_1fr] md:gap-6">
                <dt className="font-display text-xl">{ROLES[role]}</dt>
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
