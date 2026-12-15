import {
  CalendarClock,
  Check,
  Gauge,
  History,
  ListChecks,
  Scale,
  type LucideIcon,
} from "lucide-react";
import type { ReactNode } from "react";

import "./orbit.css";

const RAYON = 339;
const PAS_MAX = 3.4;
const RAD = Math.PI / 180;

/** Arrondi : le serveur et le navigateur écrivent ainsi les mêmes styles. */
const n = (valeur: number) => Number(valeur.toFixed(2));
const u = (valeur: number) => `calc(${n(valeur)} * var(--u))`;

const LILAS = "linear-gradient(150deg, #d2c3ff, #9c84f4)";
const CITRON = "linear-gradient(150deg, #e2fc94, #acdf40)";
const ABRICOT = "linear-gradient(150deg, #ffc996, #ff964a)";
const CIEL = "linear-gradient(150deg, #b9d4ff, #7ba6f5)";
const MENTHE = "linear-gradient(150deg, #a8f0de, #38c4a2)";

function Carte({
  icone: Icone,
  fond,
  titre,
  texte,
}: {
  icone: LucideIcon;
  fond: string;
  titre: string;
  texte: string;
}) {
  return (
    <div
      className="flex h-full items-center whitespace-nowrap"
      style={{ gap: u(11), paddingLeft: u(18) }}
    >
      <span
        className="grid shrink-0 place-items-center"
        style={{ width: u(28), height: u(28), borderRadius: u(8), background: fond }}
      >
        <Icone style={{ width: u(15), height: u(15) }} />
      </span>
      <span>
        <span
          className="block leading-tight font-medium tracking-tight"
          style={{ fontSize: u(17.5) }}
        >
          {titre}
        </span>
        <span className="block leading-snug text-[#5c5a55]" style={{ fontSize: u(11.5) }}>
          {texte}
        </span>
      </span>
    </div>
  );
}

function Chiffre({ fond, valeur, texte }: { fond: string; valeur: string; texte: string }) {
  return (
    <div
      className="flex h-full flex-col justify-center whitespace-nowrap"
      style={{ background: fond, paddingLeft: u(20) }}
    >
      <span
        className="font-display leading-none font-medium tracking-tight"
        style={{ fontSize: u(34) }}
      >
        {valeur}
      </span>
      <span className="font-medium" style={{ fontSize: u(11.5) }}>
        {texte}
      </span>
    </div>
  );
}

/** [angle, ouverture, position verticale, hauteur, contenu] ; valeurs de la demande D001. */
const PANNEAUX: [number, number, number, number, ReactNode?][] = [
  [
    -18.1,
    34,
    -34,
    84,
    <Carte key="a" icone={Check} fond={CITRON} titre="Acceptée" texte="Deux motifs affichés." />,
  ],
  [
    -4.9,
    32,
    102,
    75,
    <Carte key="b" icone={Scale} fond={LILAS} titre="Effort 33 %" texte="Seuil fixé à 40 %." />,
  ],
  [
    47.3,
    36,
    43,
    75,
    <Carte
      key="c"
      icone={CalendarClock}
      fond={ABRICOT}
      titre="91 829 XAF"
      texte="Par mois, sur 24 mois."
    />,
  ],
  [-41.5, 28, 88, 88, <Chiffre key="d" fond={LILAS} valeur="18 %" texte="Endettement" />],
  [44.3, 29, 150, 76, <Chiffre key="e" fond={CITRON} valeur="9,5 %" texte="Taux annuel" />],
  [
    -103.8,
    32,
    -30,
    88,
    <Carte key="f" icone={ListChecks} fond={CIEL} titre="Motifs" texte="Valeur et seuil." />,
  ],
  [112.6, 24, -22, 88, <Chiffre key="g" fond={MENTHE} valeur="60" texte="Score minimal" />],
  [-105.2, 24, 80, 76, <Chiffre key="h" fond={ABRICOT} valeur="24" texte="Mensualités" />],
  [
    115.5,
    34,
    92,
    74,
    <Carte key="i" icone={History} fond={MENTHE} titre="Historique" texte="Non modifiable." />,
  ],
  [
    160,
    32,
    -30,
    88,
    <Carte key="j" icone={Gauge} fond={CITRON} titre="Version 1" texte="Règles appliquées." />,
  ],
  [178, 26, 74, 84, <Chiffre key="k" fond={CIEL} valeur="40 %" texte="Effort maximal" />],
  [-140, 18, 70, 78],
];

/** Panneau courbe : des lames étroites posées sur un cylindre, avec un recto et un verso. */
function Panneau({ angle, ouverture, y, hauteur, children }: PanneauProps) {
  const nombre = Math.ceil(ouverture / PAS_MAX);
  const pas = ouverture / nombre;
  const largeur = RAYON * ouverture * RAD;
  const tranche = largeur / nombre;
  const corde = 2 * RAYON * Math.sin((pas * RAD) / 2) + 1.2;
  const lame = (i: number, dos: boolean) => {
    const a = n(angle - ouverture / 2 + pas * (i + 0.5));
    const decalage = (dos ? nombre - 1 - i : i) * tranche + (corde - tranche) / 2;
    return (
      <div
        key={`${i}${dos}`}
        className={dos ? "orbit-lame orbit-dos" : "orbit-lame"}
        style={{
          width: u(corde),
          height: u(hauteur),
          left: u(-corde / 2),
          top: u(y - hauteur / 2),
          transform: `rotateY(${a}deg) translateZ(${u(RAYON * Math.cos((pas * RAD) / 2))})${dos ? " rotateY(180deg)" : ""}`,
        }}
      >
        <div
          className="orbit-carte"
          style={{ width: u(largeur), height: u(hauteur), left: u(-decalage) }}
        >
          {!dos && children}
        </div>
      </div>
    );
  };
  return (
    <div className="orbit-panneau">
      {Array.from({ length: nombre }, (_, i) => [lame(i, false), lame(i, true)])}
    </div>
  );
}
type PanneauProps = {
  angle: number;
  ouverture: number;
  y: number;
  hauteur: number;
  children?: ReactNode;
};

const ARC = "M 72.5 260 A 146 146 0 1 1 347.5 260";

/** Cadran du score : l'arc rempli et le repère de seuil sont à l'échelle de 0 à 100. */
function Cadran() {
  return (
    <svg viewBox="0 0 420 420" className="orbit-cadran">
      <circle cx="210" cy="210" r="200" className="fill-surface stroke-line" />
      <g fill="none" strokeWidth="20" strokeLinecap="round">
        <path d={ARC} className="stroke-tint" />
        <path d={ARC} pathLength={100} strokeDasharray="82 100" className="stroke-accent" />
      </g>
      <text
        x="210"
        y="196"
        textAnchor="middle"
        className="fill-ink font-display"
        fontSize="118"
        fontWeight="500"
        letterSpacing="-6"
      >
        82
      </text>
      <text x="210" y="98" textAnchor="middle" className="fill-muted" fontSize="15">
        Score sur 100
      </text>
    </svg>
  );
}

/** Décor de la page d'accueil. Les mêmes valeurs sont écrites dans la section « Exemple ». */
export function Orbit() {
  return (
    <div className="orbit" aria-hidden>
      <div className="orbit-monde">
        <Cadran />
        <div className="orbit-plan">
          <div className="orbit-tour">
            {PANNEAUX.map(([angle, ouverture, y, hauteur, contenu]) => (
              <Panneau key={`${angle}`} {...{ angle, ouverture, y, hauteur }}>
                {contenu}
              </Panneau>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
