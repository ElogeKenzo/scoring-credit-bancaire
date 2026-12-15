import { CircleCheck, CircleX, Clock, PencilLine, type LucideIcon } from "lucide-react";

import { DECISIONS_AUTO, STATUTS } from "@/lib/libelles";
import type { DecisionAuto, StatutDemande } from "@/lib/types";
import { cn } from "@/lib/utils";

type Ton = readonly [LucideIcon, string];
const bon: Ton = [CircleCheck, "bg-good-tint text-good"];
const attente: Ton = [Clock, "bg-warn-tint text-warn"];
const refus: Ton = [CircleX, "bg-bad-tint text-bad"];
const neutre: Ton = [PencilLine, "bg-tint text-primary"];

const TONS: Record<StatutDemande | DecisionAuto, Ton> = {
  BROUILLON: neutre,
  SOUMISE: neutre,
  EVALUEE: neutre,
  EN_ETUDE: attente,
  APPROUVEE: bon,
  REJETEE: refus,
  ANNULEE: neutre,
  ACCEPTEE: bon,
  A_ETUDIER: attente,
  REFUSEE: refus,
};

export function Badge({ value }: { value: StatutDemande | DecisionAuto }) {
  const [Icon, tone] = TONS[value];
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-sm font-semibold whitespace-nowrap",
        tone,
      )}
    >
      <Icon className="size-3.5" aria-hidden />
      {{ ...STATUTS, ...DECISIONS_AUTO }[value]}
    </span>
  );
}
