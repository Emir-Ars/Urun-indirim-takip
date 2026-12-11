import type { ReactNode } from "react";

export interface CardProps {
  children: ReactNode;
  className?: string;
}

export function Card({ children, className = "" }: CardProps) {
  return (
    <section className={`border-t border-ink/80 pt-5 pb-2 ${className}`.trim()}>
      {children}
    </section>
  );
}
