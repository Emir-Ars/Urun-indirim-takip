import { Plus, Search, Trash2, X } from "lucide-react";
import { useMemo, useState } from "react";
import { Link } from "react-router";

import type { Product } from "../../api/types";
import { Badge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import { MAX_COMPARE_ITEMS } from "../../lib/compareStorage";
import { formatProductName } from "../../lib/format";
import { filterProductsByQuery } from "../product/productHelpers";
import { MIN_COMPARE_ITEMS } from "./compareHelpers";

export interface CompareSelectorProps {
  selectedKeys: readonly string[];
  products: readonly Product[];
  isLoadingProducts: boolean;
  onAdd: (productKey: string, label: string) => void;
  onRemove: (productKey: string) => void;
  onClear: () => void;
}

export function CompareSelector({
  selectedKeys,
  products,
  isLoadingProducts,
  onAdd,
  onRemove,
  onClear,
}: CompareSelectorProps) {
  const [query, setQuery] = useState("");

  const productByKey = useMemo(() => {
    const map = new Map<string, Product>();
    for (const product of products) {
      map.set(product.product_key, product);
    }
    return map;
  }, [products]);

  const selectedSet = useMemo(() => new Set(selectedKeys), [selectedKeys]);
  const isFull = selectedKeys.length >= MAX_COMPARE_ITEMS;

  const candidates = useMemo(() => {
    const remaining = products.filter(
      (product) => !selectedSet.has(product.product_key),
    );
    return filterProductsByQuery(remaining, query).slice(0, 8);
  }, [products, query, selectedSet]);

  return (
    <Card className="space-y-4">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-base font-semibold text-ink">
            Telefon Seçimi ({selectedKeys.length}/{MAX_COMPARE_ITEMS})
          </h2>
          <p className="text-xs text-ink-muted">
            En az {MIN_COMPARE_ITEMS}, en fazla {MAX_COMPARE_ITEMS} telefon
            seçin; karşılaştırma tek tutarlı API isteğiyle yüklenir.
          </p>
        </div>
        {selectedKeys.length > 0 && (
          <button
            type="button"
            onClick={onClear}
            className="inline-flex items-center gap-1.5 self-start rounded-lg border border-border-subtle bg-surface px-3 py-1.5 text-xs font-medium text-ink-muted transition hover:border-rose-300 hover:text-rose-700 dark:hover:border-rose-800 dark:hover:text-rose-300 sm:self-auto"
          >
            <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Seçimi temizle</span>
          </button>
        )}
      </div>

      {/* Seçili telefon çipleri */}
      {selectedKeys.length > 0 ? (
        <div
          className="flex flex-wrap gap-2"
          aria-label="Karşılaştırma için seçili telefonlar"
        >
          {selectedKeys.map((key, index) => {
            const product = productByKey.get(key);
            const label = product ? formatProductName(product) : key;
            return (
              <div
                key={key}
                className="inline-flex items-center gap-2 rounded-xl border border-border-subtle bg-surface px-3 py-1.5 text-sm"
              >
                <Badge tone="info" className="px-1.5 py-0 text-[11px]">
                  #{index + 1}
                </Badge>
                <Link
                  to={`/telefon/${key}`}
                  className="font-medium text-ink transition hover:text-accent hover:underline"
                >
                  {label}
                </Link>
                <button
                  type="button"
                  onClick={() => onRemove(key)}
                  aria-label={`${label} telefonunu karşılaştırmadan çıkar`}
                  className="rounded-md p-0.5 text-ink-muted transition hover:bg-surface-muted hover:text-ink"
                >
                  <X className="h-3.5 w-3.5" aria-hidden="true" />
                </button>
              </div>
            );
          })}
        </div>
      ) : (
        <p className="rounded-xl border border-dashed border-border-subtle bg-surface px-4 py-3 text-xs text-ink-muted">
          Henüz telefon seçilmedi. Aşağıdaki arama kutusundan en az{" "}
          {MIN_COMPARE_ITEMS} telefon ekleyin.
        </p>
      )}

      {/* Katalogdan telefon ekleme alanı */}
      <div className="space-y-2">
        <div className="relative">
          <Search
            className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-ink-muted"
            aria-hidden="true"
          />
          <input
            type="search"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            disabled={isFull}
            placeholder={
              isFull
                ? `En fazla ${MAX_COMPARE_ITEMS} telefon karşılaştırılabilir`
                : "Eklemek için marka, model veya kapasite ara (ör. iPhone 16, S25)…"
            }
            aria-label="Karşılaştırmaya eklenecek telefon ara"
            className="w-full rounded-xl border border-border-subtle bg-surface py-2 pr-3 pl-9 text-sm text-ink placeholder:text-ink-muted focus:border-accent focus:outline-none disabled:cursor-not-allowed disabled:opacity-60"
          />
        </div>

        {!isFull && (
          <div className="flex flex-wrap gap-1.5">
            {isLoadingProducts && products.length === 0 ? (
              <span className="text-xs text-ink-muted">
                Katalog yükleniyor…
              </span>
            ) : candidates.length === 0 ? (
              <span className="text-xs text-ink-muted">
                Aramanızla eşleşen eklenebilir telefon bulunamadı.
              </span>
            ) : (
              candidates.map((product) => {
                const label = formatProductName(product);
                return (
                  <button
                    key={product.product_key}
                    type="button"
                    onClick={() => {
                      onAdd(product.product_key, label);
                      setQuery("");
                    }}
                    className="inline-flex items-center gap-1 rounded-lg border border-border-subtle bg-surface px-2.5 py-1 text-xs font-medium text-ink transition hover:border-accent hover:text-accent"
                  >
                    <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                    <span>{label}</span>
                  </button>
                );
              })
            )}
          </div>
        )}
      </div>
    </Card>
  );
}
