"use client";

import { Moon, Sun } from "lucide-react";

/** Le choix est gardé dans un cookie : le serveur rend la page directement dans le bon thème. */
function toggleTheme() {
  const root = document.documentElement;
  const theme = root.dataset.theme === "dark" ? "light" : "dark";
  root.dataset.theme = theme;
  document.cookie = `theme=${theme}; path=/; max-age=31536000; SameSite=Strict`;
}

export function ThemeToggle() {
  return (
    <button
      type="button"
      aria-label="Changer de thème"
      title="Changer de thème"
      onClick={toggleTheme}
      className="border-field hover:bg-tint grid size-10 shrink-0 place-items-center rounded-full border transition-colors"
    >
      <Moon className="size-4 dark:hidden" aria-hidden />
      <Sun className="hidden size-4 dark:block" aria-hidden />
    </button>
  );
}
