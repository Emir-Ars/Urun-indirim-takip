import type { ReactNode } from "react";

import { Badge } from "../components/ui/Badge";
import { Card } from "../components/ui/Card";

export interface PlaceholderPageProps {
  stepLabel: string;
  title: string;
  description: string;
  plannedItems: readonly string[];
  extra?: ReactNode;
}

export function PlaceholderPage({
  stepLabel,
  title,
  description,
  plannedItems,
  extra,
}: PlaceholderPageProps) {
  return (
    <div className="space-y-6">
      <div className="space-y-2">
        <Badge tone="info">{stepLabel}</Badge>
        <h1 className="text-2xl font-semibold tracking-tight text-ink sm:text-3xl">
          {title}
        </h1>
        <p className="max-w-2xl text-sm text-ink-muted sm:text-base">
          {description}
        </p>
      </div>

      <Card className="space-y-4">
        <h2 className="text-sm font-semibold tracking-tight text-ink">
          Bu sayfada planlanan içerik
        </h2>
        <ul className="list-disc space-y-1.5 pl-5 text-sm text-ink-muted">
          {plannedItems.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
        {extra}
      </Card>
    </div>
  );
}
