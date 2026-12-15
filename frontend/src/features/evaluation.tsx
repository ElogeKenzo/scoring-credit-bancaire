import { Badge } from "@/components/badges";
import { formatNombre, formatPourcent, formatXaf } from "@/lib/format";
import type { Evaluation } from "@/lib/types";

/** Résultat d'évaluation (maquette 2). */
export function EvaluationResult({ evaluation: e }: { evaluation: Evaluation }) {
  const rows = [
    ["Ratio d'endettement", formatPourcent(e.ratio_endettement_pct)],
    ["Mensualité estimée", formatXaf(e.mensualite)],
    ["Taux d'effort après octroi", formatPourcent(e.taux_effort_pct)],
  ];
  return (
    <div className="grid gap-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p>
          <span className="text-muted block text-sm">Score de crédit</span>
          <strong className="font-display text-gradient text-5xl font-extrabold">
            {formatNombre(e.score)}
          </strong>
          <span className="text-muted text-xl"> / 100</span>
        </p>
        <p className="text-right">
          <span className="text-muted mb-1 block text-sm">Décision automatique</span>
          <Badge value={e.decision_auto} />
        </p>
      </div>
      <div className="bg-tint h-2.5 rounded-full" aria-hidden>
        <div
          className="from-accent to-accent-2 h-2.5 rounded-full bg-linear-to-r"
          style={{ width: `${e.score}%` }}
        />
      </div>
      <dl className="divide-line divide-y">
        {rows.map(([label, value]) => (
          <div key={label} className="flex justify-between gap-4 py-2">
            <dt>{label}</dt>
            <dd className="font-semibold tabular-nums">{value}</dd>
          </div>
        ))}
      </dl>
      <div>
        <h3 className="mb-1 font-semibold">Motifs</h3>
        <ul className="list-disc pl-5">
          {e.motifs.map((motif) => (
            <li key={motif}>{motif}</li>
          ))}
        </ul>
      </div>
      <p className="text-muted text-sm">Règles de scoring, version {e.version_regles}</p>
    </div>
  );
}
