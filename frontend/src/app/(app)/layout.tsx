"use client";

import { LogOut } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";

import { Brand } from "@/components/brand";
import { ThemeToggle } from "@/components/theme-toggle";
import { Button } from "@/components/ui/button";
import { ErrorMessage, Loading } from "@/components/ui/feedback";
import { NAVIGATION, ROLES } from "@/lib/libelles";
import { useLogout, useSession } from "@/lib/session";
import { cn } from "@/lib/utils";

export default function AppLayout({ children }: { children: ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const { data: user, error } = useSession();
  const logout = useLogout();
  const [logoutError, setLogoutError] = useState<Error | null>(null);

  useEffect(() => {
    if (user === null) router.replace("/connexion");
  }, [router, user]);

  if (!user) {
    return <main className="p-6">{error ? <ErrorMessage error={error} /> : <Loading />}</main>;
  }
  return (
    <>
      <a
        href="#contenu"
        className="bg-surface sr-only z-40 px-4 py-2 focus:not-sr-only focus:absolute"
      >
        Aller au contenu
      </a>
      <header className="bg-page/80 border-line z-10 border-b backdrop-blur-md md:sticky md:top-0 print:hidden">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-8 px-4">
          <Brand />
          <nav
            aria-label="Navigation principale"
            className="order-last w-full md:order-none md:w-auto"
          >
            <ul className="border-line mb-3 flex w-fit flex-wrap gap-1 rounded-3xl border p-1 md:mb-0">
              {NAVIGATION[user.role].map(([href, label]) => {
                const current = pathname.startsWith(href);
                return (
                  <li key={href}>
                    <Link
                      href={href}
                      aria-current={current ? "page" : undefined}
                      className={cn(
                        "text-muted hover:bg-tint hover:text-ink inline-block rounded-full px-3.5 py-1.5 text-sm font-medium transition-colors",
                        current &&
                          "bg-primary text-on-primary hover:bg-primary hover:text-on-primary",
                      )}
                    >
                      {label}
                    </Link>
                  </li>
                );
              })}
            </ul>
          </nav>
          <div className="ml-auto flex items-center gap-2 text-right text-sm">
            <p>
              <span className="block font-semibold">{user.nom}</span>
              <span className="text-muted block">
                {ROLES[user.role]}
                {user.agence_nom && `, ${user.agence_nom}`}
              </span>
            </p>
            <ThemeToggle />
            <Button
              variant="ghost"
              aria-label="Se déconnecter"
              title="Se déconnecter"
              onClick={() => logout().catch(setLogoutError)}
            >
              <LogOut aria-hidden />
            </Button>
          </div>
        </div>
      </header>
      <main id="contenu" tabIndex={-1} className="mx-auto max-w-6xl px-4 py-8 outline-none">
        <ErrorMessage error={logoutError} />
        {children}
      </main>
    </>
  );
}
