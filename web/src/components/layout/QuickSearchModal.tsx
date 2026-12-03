import { ArrowRight, Search, Smartphone, X } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router";

import { useProducts } from "../../api";
import { filterProductsByQuery } from "../../features/product/productHelpers";
import { formatProductName } from "../../lib/format";

export interface QuickSearchModalProps {
  open: boolean;
  onClose: () => void;
}

export function QuickSearchModal({ open, onClose }: QuickSearchModalProps) {
  const navigate = useNavigate();
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [query, setQuery] = useState("");
  const [activeIndex, setActiveIndex] = useState(0);

  const products = useProducts({ enabled: open });

  const results = useMemo(() => {
    const list = products.data ?? [];
    return filterProductsByQuery(list, query).slice(0, 12);
  }, [products.data, query]);

  const clampedIndex =
    results.length === 0 ? 0 : Math.min(activeIndex, results.length - 1);

  useEffect(() => {
    if (!open) {
      return;
    }
    inputRef.current?.focus();
  }, [open]);

  if (!open) {
    return null;
  }

  function handleSelect(productKey: string) {
    setQuery("");
    setActiveIndex(0);
    onClose();
    void navigate(`/telefon/${encodeURIComponent(productKey)}`);
  }

  function handleKeyDown(event: React.KeyboardEvent<HTMLInputElement>) {
    if (event.key === "Escape") {
      event.preventDefault();
      onClose();
      return;
    }
    if (event.key === "ArrowDown") {
      event.preventDefault();
      setActiveIndex((prev) =>
        results.length === 0 ? 0 : (prev + 1) % results.length,
      );
      return;
    }
    if (event.key === "ArrowUp") {
      event.preventDefault();
      setActiveIndex((prev) =>
        results.length === 0 ? 0 : (prev - 1 + results.length) % results.length,
      );
      return;
    }
    if (event.key === "Enter") {
      const target = results[clampedIndex];
      if (target) {
        event.preventDefault();
        handleSelect(target.product_key);
      }
    }
  }

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Hızlı telefon arama"
      className="fixed inset-0 z-50 flex items-start justify-center bg-slate-950/50 px-4 pt-20 backdrop-blur-xs"
      onClick={(event) => {
        if (event.target === event.currentTarget) {
          onClose();
        }
      }}
    >
      <div className="w-full max-w-xl overflow-hidden rounded-2xl border border-border-subtle bg-surface-elevated shadow-2xl">
        <div className="flex items-center gap-3 border-b border-border-subtle px-4 py-3">
          <Search
            className="h-4 w-4 shrink-0 text-ink-muted"
            aria-hidden="true"
          />
          <input
            ref={inputRef}
            type="search"
            value={query}
            onChange={(event) => {
              setQuery(event.target.value);
              setActiveIndex(0);
            }}
            onKeyDown={handleKeyDown}
            placeholder="Telefon ara (ör. iPhone 16 Pro, S25, Redmi 256)…"
            aria-label="Hızlı arama"
            className="w-full bg-transparent text-sm text-ink placeholder:text-ink-muted/70 focus:outline-none"
          />
          <button
            type="button"
            onClick={onClose}
            aria-label="Hızlı aramayı kapat"
            className="rounded-lg p-1 text-ink-muted hover:bg-surface-muted hover:text-ink"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>

        <div className="max-h-80 overflow-y-auto p-2">
          {products.isPending ? (
            <div className="space-y-2 p-2">
              {Array.from({ length: 4 }, (_, index) => (
                <div
                  key={index}
                  className="h-10 animate-pulse rounded-lg bg-surface-muted"
                />
              ))}
            </div>
          ) : products.isError ? (
            <p className="px-3 py-6 text-center text-sm text-rose-600 dark:text-rose-400">
              {products.error.message}
            </p>
          ) : results.length === 0 ? (
            <p className="px-3 py-8 text-center text-sm text-ink-muted">
              Aramanıza uyan telefon bulunamadı.
            </p>
          ) : (
            <ul
              role="listbox"
              aria-label="Arama sonuçları"
              className="space-y-1"
            >
              {results.map((product, index) => {
                const isActive = index === clampedIndex;
                return (
                  <li
                    key={product.product_key}
                    role="option"
                    aria-selected={isActive}
                  >
                    <button
                      type="button"
                      onClick={() => handleSelect(product.product_key)}
                      onMouseEnter={() => setActiveIndex(index)}
                      className={`flex w-full items-center justify-between gap-3 rounded-xl px-3 py-2.5 text-left text-sm transition-colors ${
                        isActive
                          ? "bg-accent-soft text-accent"
                          : "text-ink hover:bg-surface-muted"
                      }`}
                    >
                      <span className="flex min-w-0 items-center gap-2.5">
                        <Smartphone
                          className="h-4 w-4 shrink-0 text-ink-muted"
                          aria-hidden="true"
                        />
                        <span className="truncate font-medium">
                          {formatProductName(product)}
                        </span>
                      </span>
                      <ArrowRight
                        className="h-4 w-4 shrink-0 text-ink-muted"
                        aria-hidden="true"
                      />
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </div>

        <div className="flex items-center justify-between border-t border-border-subtle bg-surface-muted/50 px-4 py-2 text-[11px] text-ink-muted">
          <span>↑↓ gezin · Enter aç · Esc kapat</span>
          <span>Ctrl+K</span>
        </div>
      </div>
    </div>
  );
}
