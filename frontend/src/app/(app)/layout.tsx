"use client";

import { LogOut } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";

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
        className="bg-surface sr-only z-30 px-4 py-2 focus:not-sr-only focus:absolute"
      >
        Aller au contenu
      </a>
      <header className="bg-surface border-line border-b print:hidden">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-8 px-4">
          <span className="py-3 font-bold">Scoring de crédit</span>
          <nav
            aria-label="Navigation principale"
            className="order-last w-full md:order-none md:w-auto"
          >
            <ul className="flex flex-wrap gap-x-5">
              {NAVIGATION[user.role].map(([href, label]) => {
                const current = pathname.startsWith(href);
                return (
                  <li key={href}>
                    <Link
                      href={href}
                      aria-current={current ? "page" : undefined}
                      className={cn(
                        "hover:text-primary inline-block border-b-3 border-transparent py-3",
                        current && "border-primary text-primary font-semibold",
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
