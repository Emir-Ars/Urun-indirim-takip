import { GitCompareArrows, X } from "lucide-react";
import { Link } from "react-router";

import {
  MAX_COMPARE_ITEMS,
  type CompareTrayItem,
} from "../../lib/compareStorage";

export type { CompareTrayItem };

export interface CompareTrayProps {
  items: readonly CompareTrayItem[];
  onRemove: (productKey: string) => void;
  onClear: () => void;
}

export function CompareTray({ items, onRemove, onClear }: CompareTrayProps) {
  if (items.length === 0) {
    return null;
  }

  const canCompare = items.length >= 2 && items.length <= MAX_COMPARE_ITEMS;
  const compareHref = `/karsilastir?keys=${items.map((item) => encodeURIComponent(item.key)).join(",")}`;

  return (
    <aside
      aria-label="Karşılaştırma sepeti"
      className="sticky bottom-4 z-20 rounded-2xl border border-accent/30 bg-surface-elevated/95 p-3.5 shadow-lg backdrop-blur-md"
    >
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-ink tabular-nums">
            <GitCompareArrows
              className="h-4 w-4 text-accent"
              aria-hidden="true"
            />
            <span>
              Karşılaştırma ({items.length}/{MAX_COMPARE_ITEMS})
            </span>
          </span>

          {items.map((item) => (
            <span
              key={item.key}
              className="inline-flex items-center gap-1 rounded-full border border-border-subtle bg-surface-muted px-2.5 py-1 text-xs font-medium text-ink"
            >
              <span className="max-w-[180px] truncate">{item.label}</span>
              <button
                type="button"
                onClick={() => onRemove(item.key)}
                aria-label={`${item.label} karşılaştırmadan çıkar`}
                className="rounded-full p-0.5 text-ink-muted hover:bg-surface hover:text-ink"
              >
                <X className="h-3 w-3" aria-hidden="true" />
              </button>
            </span>
          ))}
        </div>

        <div className="flex shrink-0 items-center gap-2">
          <button
            type="button"
            onClick={onClear}
            className="rounded-lg border border-border-subtle bg-surface px-3 py-1.5 text-xs font-medium text-ink-muted transition-colors hover:bg-surface-muted hover:text-ink"
          >
            Temizle
          </button>

          {canCompare ? (
            <Link
              to={compareHref}
              className="inline-flex items-center gap-1.5 rounded-lg bg-accent px-4 py-1.5 text-xs font-semibold text-accent-ink transition-opacity hover:opacity-90"
            >
              <span>
                Karşılaştır ({items.length}/{MAX_COMPARE_ITEMS})
              </span>
            </Link>
          ) : (
            <span className="rounded-lg bg-surface-muted px-3 py-1.5 text-xs font-medium text-ink-muted">
              En az 2 telefon seçin
            </span>
          )}
        </div>
      </div>
    </aside>
  );
}
