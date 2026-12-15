"use client";

import { X } from "lucide-react";
import { Dialog as Radix } from "radix-ui";
import { useRef, type ReactNode } from "react";

type Props = {
  title: string;
  description?: string;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  children: ReactNode;
};

export function Dialog({ title, description, open, onOpenChange, children }: Props) {
  const opener = useRef<Element | null>(null);
  return (
    <Radix.Root open={open} onOpenChange={onOpenChange}>
      <Radix.Portal>
        <Radix.Overlay className="bg-black/70 backdrop-blur-sm fixed inset-0 z-20" />
        <Radix.Content
          className="card fixed top-1/2 left-1/2 z-30 max-h-[90dvh] w-[min(36rem,calc(100vw-2rem))] -translate-x-1/2 -translate-y-1/2 overflow-y-auto p-6 shadow-xl"
          // Ouverte sans déclencheur Radix : le focus est rendu ici au bouton d'origine.
          onOpenAutoFocus={() => {
            opener.current = document.activeElement;
          }}
          onCloseAutoFocus={(event) => {
            event.preventDefault();
            if (opener.current instanceof HTMLElement) opener.current.focus();
          }}
          {...(description ? {} : { "aria-describedby": undefined })}
        >
          <div className="mb-4 flex items-start justify-between gap-4">
            <Radix.Title className="font-display text-2xl font-medium tracking-tight">
              {title}
            </Radix.Title>
            <Radix.Close className="hover:bg-tint -m-2 rounded-md p-2" aria-label="Fermer">
              <X className="size-5" aria-hidden />
            </Radix.Close>
          </div>
          {description && (
            <Radix.Description className="text-muted mb-4">{description}</Radix.Description>
          )}
          {children}
        </Radix.Content>
      </Radix.Portal>
    </Radix.Root>
  );
}
