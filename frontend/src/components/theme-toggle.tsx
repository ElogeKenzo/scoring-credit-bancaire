"use client";

import { Moon, Sun } from "lucide-react";

/** Le choix est gardé dans un cookie : le serveur rend la page directement dans le bon thème. */
function toggleTheme() {
  const root = document.documentElement;
  const theme = root.dataset.theme === "light" ? "dark" : "light";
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
      <Sun className="light:hidden size-4" aria-hidden />
      <Moon className="light:block hidden size-4" aria-hidden />
    </button>
  );
}
