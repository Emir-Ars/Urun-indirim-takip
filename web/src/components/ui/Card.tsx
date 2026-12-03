import type { ReactNode } from "react";

export interface CardProps {
  children: ReactNode;
  className?: string;
}

export function Card({ children, className = "" }: CardProps) {
  return (
    <section
      className={`rounded-2xl border border-border-subtle bg-surface-elevated p-5 shadow-xs ${className}`.trim()}
    >
      {children}
    </section>
  );
}
