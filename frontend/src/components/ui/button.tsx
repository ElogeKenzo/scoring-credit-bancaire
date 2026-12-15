import { cva, type VariantProps } from "class-variance-authority";
import { Slot } from "radix-ui";
import type { ComponentProps } from "react";

import { cn } from "@/lib/utils";

const button = cva(
  "inline-flex min-h-10 items-center justify-center gap-2 rounded-lg border px-4 py-2 text-sm font-semibold whitespace-nowrap transition-colors disabled:opacity-60 [&_svg]:size-4 [&_svg]:shrink-0",
  {
    variants: {
      variant: {
        primary:
          "border-primary bg-primary text-white hover:bg-primary-dark shadow-primary/25 shadow-lg",
        secondary: "border-field bg-surface text-ink hover:bg-tint",
        danger: "border-bad bg-surface text-bad hover:bg-bad-tint",
        ghost: "text-accent border-transparent px-2 hover:underline",
      },
    },
    defaultVariants: { variant: "secondary" },
  },
);

type Props = ComponentProps<"button"> &
  VariantProps<typeof button> & { asChild?: boolean; pending?: boolean };

/** Désactivé pendant l'envoi, pour éviter un double enregistrement. */
export function Button({ variant, asChild, pending, className, disabled, ...props }: Props) {
  const Component = asChild ? Slot.Root : "button";
  return (
    <Component
      type={asChild ? undefined : "button"}
      className={cn(button({ variant }), className)}
      disabled={asChild ? undefined : disabled || pending}
      aria-busy={pending || undefined}
      {...props}
    />
  );
}
