import { Rocket } from "lucide-react";
import Link from "next/link";

export function Brand() {
  return (
    <Link href="/" className="font-display flex items-center gap-2 py-3 text-lg font-bold">
      <Rocket className="text-accent size-5" aria-hidden />
      <span>
        Scoring de <span className="text-gradient">crédit</span>
      </span>
    </Link>
  );
}
