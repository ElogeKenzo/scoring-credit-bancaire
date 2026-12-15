"use client";

import { Bar, BarChart, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { formatNombre } from "@/lib/format";

export type ChartRow = { libelle: string; nombre: number; montant: number };

/** Une seule série, donc une seule couleur ; le tableau voisin donne les valeurs exactes. */
export function DecisionChart({ rows }: { rows: ChartRow[] }) {
  return (
    <div aria-hidden className="h-44 min-w-0">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={rows} layout="vertical" margin={{ right: 40 }} accessibilityLayer={false}>
          <XAxis type="number" hide domain={[0, "dataMax"]} />
          <YAxis
            type="category"
            dataKey="libelle"
            width={84}
            axisLine={false}
            tickLine={false}
            tick={{ fill: "var(--color-ink)", fontSize: 14 }}
          />
          <Tooltip
            cursor={{ fill: "var(--color-tint)" }}
            contentStyle={{
              background: "var(--color-surface)",
              border: "1px solid var(--color-line)",
              borderRadius: 8,
            }}
            itemStyle={{ color: "var(--color-ink)" }}
            formatter={(value) => [formatNombre(Number(value)), "Demandes"]}
          />
          <Bar
            dataKey="nombre"
            fill="var(--color-accent)"
            barSize={22}
            radius={[0, 4, 4, 0]}
            isAnimationActive={false}
          >
            <LabelList dataKey="nombre" position="right" fill="var(--color-ink)" fontSize={14} />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
