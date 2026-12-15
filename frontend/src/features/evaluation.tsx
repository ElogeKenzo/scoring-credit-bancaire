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
          <strong className="font-display mt-2 inline-block text-6xl font-medium tracking-tight">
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
        <div className="bg-accent h-2.5 rounded-full" style={{ width: `${e.score}%` }} />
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
        <h3 className="mb-1 text-lg">Motifs</h3>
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
