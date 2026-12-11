import type { ReactNode } from "react";

export type BadgeTone = "neutral" | "info" | "success" | "warning" | "danger";

export interface BadgeProps {
  children: ReactNode;
  tone?: BadgeTone;
  className?: string;
  title?: string;
}

const TONE_CLASSES: Readonly<Record<BadgeTone, string>> = {
  // Rozet zemini yazı renginin şeffaf tonudur: açıkta %10 zemin ve %22
  // kenarlık, koyuda %14 zemin ve %28 kenarlık.
  neutral:
    "border-ink-muted/22 bg-ink-muted/10 text-ink-muted dark:border-ink-muted/28 dark:bg-ink-muted/14",
  info: "border-hb/22 bg-hb/10 text-hb-fg dark:border-hb/28 dark:bg-hb/14",
  success:
    "border-positive/22 bg-positive/10 text-positive-fg dark:border-positive/28 dark:bg-positive/14",
  warning:
    "border-warning/22 bg-warning/10 text-warning-fg dark:border-warning/28 dark:bg-warning/14",
  danger:
    "border-danger/22 bg-danger/10 text-danger-fg dark:border-danger/28 dark:bg-danger/14",
};

export function Badge({
  children,
  tone = "neutral",
  className = "",
  title,
}: BadgeProps) {
  return (
    <span
      title={title}
      className={`inline-flex items-center gap-1.5 rounded border px-2 py-0.5 text-xs font-medium tracking-tight ${TONE_CLASSES[tone]} ${className}`.trim()}
    >
      {children}
    </span>
  );
}
