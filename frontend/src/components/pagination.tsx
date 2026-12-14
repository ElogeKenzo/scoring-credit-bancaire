import { Button } from "@/components/ui/button";
import { formatNombre } from "@/lib/format";

type Props = {
  data: { page: number; size: number; total: number };
  onPage: (page: number) => void;
};

export function Pagination({ data: { page, size, total }, onPage }: Props) {
  const last = Math.max(1, Math.ceil(total / size));
  return (
    <nav aria-label="Pagination" className="mt-4 flex flex-wrap items-center justify-between gap-3">
      <p className="text-muted text-sm">
        {formatNombre(total)} {total > 1 ? "résultats" : "résultat"}, page {page} sur {last}
      </p>
      {last > 1 && (
        <div className="flex gap-2">
          <Button disabled={page <= 1} onClick={() => onPage(page - 1)}>
            Page précédente
          </Button>
          <Button disabled={page >= last} onClick={() => onPage(page + 1)}>
            Page suivante
          </Button>
        </div>
      )}
    </nav>
  );
}
