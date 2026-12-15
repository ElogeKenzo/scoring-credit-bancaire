import { Search } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/field";

export function SearchForm({ onSearch }: { onSearch: (q: string) => void }) {
  return (
    <form
      role="search"
      className="flex max-w-xl items-end gap-2"
      onSubmit={(event) => {
        event.preventDefault();
        event.stopPropagation(); // Peut s'ouvrir depuis le formulaire d'une demande.
        onSearch(String(new FormData(event.currentTarget).get("q")).trim());
      }}
    >
      <div className="grow">
        <Input label="Nom ou identifiant du client" name="q" type="search" maxLength={100} />
      </div>
      <Button type="submit">
        <Search aria-hidden />
        Rechercher
      </Button>
    </form>
  );
}
