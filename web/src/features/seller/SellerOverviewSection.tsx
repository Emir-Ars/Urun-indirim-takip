import {
  AlertTriangle,
  Clock,
  Flame,
  PackageCheck,
  Search,
  Smartphone,
  TrendingDown,
} from "lucide-react";
import { useMemo, useState, type ReactNode } from "react";
import { Link, useNavigate } from "react-router";

import type {
  SellerOverviewItem,
  SellerOverviewResponse,
} from "../../api/types";
import { Badge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import {
  EMPTY_VALUE,
  formatInteger,
  formatMoney,
  formatProbability,
  formatProductName,
  formatRelativeTime,
} from "../../lib/format";
import {
  CONFIDENCE_LABELS,
  CONFIDENCE_TONES,
  SEVERITY_TONES,
  WARNING_LABELS,
  worstSeverity,
} from "./sellerHelpers";

export const HIGH_DROP_RISK = 0.5;
export const HIGH_SCARCITY = 0.7;

type QuickFilter = "all" | "high_risk" | "high_scarcity";

const QUICK_FILTERS: ReadonlyArray<{ value: QuickFilter; label: string }> = [
  { value: "all", label: "Tümü" },
  { value: "high_risk", label: "Yüksek Risk" },
  { value: "high_scarcity", label: "Yüksek Kıtlık" },
];

const INPUT_CLASS =
  "h-9 w-full rounded-lg border border-border-subtle bg-surface px-3 text-sm text-ink placeholder:text-ink-muted/70 transition-colors focus:border-accent focus:outline-none";

export interface SellerOverviewSectionProps {
  overview: SellerOverviewResponse | undefined;
  isPending: boolean;
  selectedKey: string | null;
}

function normalize(text: string): string {
  return text.toLocaleLowerCase("tr-TR");
}

function KpiCard({
  label,
  value,
  icon,
  hint,
}: {
  label: string;
  value: number;
  icon: ReactNode;
  hint: string;
}) {
  return (
    <Card className="flex flex-col justify-between gap-2">
      <div className="flex items-center justify-between text-xs font-medium text-ink-muted">
        <span>{label}</span>
        {icon}
      </div>
      <div
        className="tabular-nums text-3xl font-semibold tracking-tight text-ink"
        aria-label={`${label}: ${formatInteger(value)}`}
      >
        {formatInteger(value)}
      </div>
      <p className="text-xs text-ink-muted">{hint}</p>
    </Card>
  );
}

function KpiSkeleton() {
  return (
    <div
      aria-label="Satıcı göstergeleri yükleniyor"
      className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5"
    >
      {Array.from({ length: 5 }, (_, index) => (
        <Card key={index} className="space-y-3">
          <div className="h-4 w-24 animate-pulse rounded bg-surface-muted" />
          <div className="h-8 w-14 animate-pulse rounded bg-surface-muted" />
        </Card>
      ))}
    </div>
  );
}

function RiskCell({ item }: { item: SellerOverviewItem }) {
  if (item.shadow_state === "preview" && item.drop_probability != null) {
    const high = item.drop_probability >= HIGH_DROP_RISK;
    return (
      <div className="space-y-0.5 tabular-nums">
        <span className={`font-medium ${high ? "text-danger-fg" : "text-ink"}`}>
          {formatProbability(item.drop_probability)}
        </span>
        {item.natural_frequency_out_of_10 != null ? (
          <span className="block text-[11px] text-ink-muted">
            {item.natural_frequency_out_of_10}/10 · gölge
          </span>
        ) : null}
      </div>
    );
  }
  return (
    <span className="text-xs text-ink-muted">
      {item.shadow_state === "insufficient_data"
        ? "Veri yetersiz"
        : "Gölge kaydı yok"}
    </span>
  );
}

export function SellerOverviewSection({
  overview,
  isPending,
  selectedKey,
}: SellerOverviewSectionProps) {
  const navigate = useNavigate();
  const [search, setSearch] = useState("");
  const [brand, setBrand] = useState("");
  const [quick, setQuick] = useState<QuickFilter>("all");

  const items = useMemo(() => overview?.items ?? [], [overview?.items]);
  const brands = useMemo(
    () =>
      Array.from(new Set(items.map((item) => item.product.brand))).sort(
        (a, b) => a.localeCompare(b, "tr"),
      ),
    [items],
  );

  const filtered = useMemo(() => {
    const needle = normalize(search.trim());
    return items.filter((item) => {
      if (brand && item.product.brand !== brand) return false;
      if (
        quick === "high_risk" &&
        !(
          item.drop_probability != null &&
          item.drop_probability >= HIGH_DROP_RISK
        )
      ) {
        return false;
      }
      if (quick === "high_scarcity" && item.scarcity_ratio < HIGH_SCARCITY) {
        return false;
      }
      if (needle) {
        const haystack = normalize(
          `${formatProductName(item.product)} ${item.product.product_key}`,
        );
        if (!haystack.includes(needle)) return false;
      }
      return true;
    });
  }, [brand, items, quick, search]);

  if (isPending || !overview) {
    return (
      <div className="space-y-4">
        <KpiSkeleton />
        <Card className="h-64 animate-pulse bg-surface-muted/40">
          <span className="sr-only">Ürün listesi yükleniyor</span>
        </Card>
      </div>
    );
  }

  const { totals } = overview;

  return (
    <div className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <KpiCard
          label="Toplam Ürün"
          value={totals.total_products}
          hint="Etkin katalogdaki telefonlar"
          icon={
            <Smartphone className="h-4 w-4 text-accent" aria-hidden="true" />
          }
        />
        <KpiCard
          label="Öneri Hazır"
          value={totals.ready_advice_count}
          hint="Fiyat bandı üretilebilen ürünler"
          icon={
            <PackageCheck
              className="h-4 w-4 text-positive"
              aria-hidden="true"
            />
          }
        />
        <KpiCard
          label="Yüksek Düşüş Riski"
          value={totals.high_drop_risk_count}
          hint="Gölge ön izleme olasılığı ≥ %50"
          icon={
            <TrendingDown className="h-4 w-4 text-danger" aria-hidden="true" />
          }
        />
        <KpiCard
          label="Yüksek Kıtlık"
          value={totals.high_scarcity_count}
          hint="Kıtlık oranı ≥ %70"
          icon={<Flame className="h-4 w-4 text-warning" aria-hidden="true" />}
        />
        <KpiCard
          label="Bayat Veri"
          value={totals.stale_count}
          hint="En ucuz fiyatı 18 saatten eski"
          icon={<Clock className="h-4 w-4 text-ink-muted" aria-hidden="true" />}
        />
      </div>

      <Card className="space-y-4">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <h2 className="text-lg font-medium tracking-tight text-ink">
              Ürün Fiyat Önerileri
            </h2>
            <p className="mt-0.5 text-xs text-ink-muted tabular-nums">
              Varsayılan tarifeyle, maliyet girilmeden hesaplanır · Güncelleme{" "}
              {formatRelativeTime(overview.generated_at)} ·{" "}
              {formatInteger(filtered.length)} / {formatInteger(items.length)}{" "}
              ürün
            </p>
          </div>
          <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
            <label className="relative block sm:w-56">
              <span className="sr-only">Telefon ara</span>
              <Search
                className="pointer-events-none absolute top-1/2 left-2.5 h-3.5 w-3.5 -translate-y-1/2 text-ink-muted"
                aria-hidden="true"
              />
              <input
                type="search"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Telefon ara"
                className={`${INPUT_CLASS} pl-8`}
              />
            </label>
            <label className="block sm:w-40">
              <span className="sr-only">Marka</span>
              <select
                value={brand}
                onChange={(event) => setBrand(event.target.value)}
                aria-label="Marka filtresi"
                className={INPUT_CLASS}
              >
                <option value="">Tüm markalar</option>
                {brands.map((name) => (
                  <option key={name} value={name}>
                    {name}
                  </option>
                ))}
              </select>
            </label>
            <div
              role="group"
              aria-label="Hızlı filtre"
              className="inline-flex rounded-lg border border-border-subtle bg-surface p-0.5"
            >
              {QUICK_FILTERS.map((item) => (
                <button
                  key={item.value}
                  type="button"
                  onClick={() => setQuick(item.value)}
                  aria-pressed={quick === item.value}
                  className={`rounded-md px-2.5 py-1 text-xs font-medium whitespace-nowrap transition-colors ${
                    quick === item.value
                      ? "bg-accent text-accent-ink"
                      : "text-ink-muted hover:text-ink"
                  }`}
                >
                  {item.label}
                </button>
              ))}
            </div>
          </div>
        </div>

        {filtered.length === 0 ? (
          <p className="rounded-xl bg-surface-muted/60 px-4 py-8 text-center text-sm text-ink-muted">
            Filtrelere uyan telefon bulunmuyor.
          </p>
        ) : (
          <div className="max-h-[28rem] overflow-auto">
            <table className="w-full min-w-[860px] text-left text-sm">
              <thead className="sticky top-0 z-10 bg-surface text-xs text-ink-muted">
                <tr className="border-b border-border-subtle">
                  <th scope="col" className="py-2 pr-3 font-medium">
                    Telefon
                  </th>
                  <th scope="col" className="px-3 py-2 text-right font-medium">
                    En Ucuz Temiz Rakip
                  </th>
                  <th scope="col" className="px-3 py-2 text-right font-medium">
                    Dengeli Öneri
                  </th>
                  <th scope="col" className="px-3 py-2 text-right font-medium">
                    Kıtlık
                  </th>
                  <th scope="col" className="px-3 py-2 font-medium">
                    7g Düşüş Riski
                  </th>
                  <th scope="col" className="px-3 py-2 font-medium">
                    Güven
                  </th>
                  <th scope="col" className="py-2 pl-3 font-medium">
                    Uyarılar
                  </th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((item) => {
                  const key = item.product.product_key;
                  const isSelected = key === selectedKey;
                  const name = formatProductName(item.product);
                  return (
                    <tr
                      key={key}
                      aria-current={isSelected ? "true" : undefined}
                      onClick={() => {
                        void navigate(`/satici/${key}`);
                      }}
                      className={`cursor-pointer border-b border-border-subtle/70 transition-colors ${
                        isSelected
                          ? "bg-accent-soft/70"
                          : "hover:bg-surface-muted/60"
                      }`}
                    >
                      <td
                        className={`py-2.5 pr-3 ${isSelected ? "border-l-2 border-accent pl-2" : "pl-0"}`}
                      >
                        <Link
                          to={`/satici/${key}`}
                          onClick={(event) => event.stopPropagation()}
                          className="font-medium text-ink hover:text-accent"
                        >
                          {name}
                        </Link>
                        {item.is_stale ? (
                          <Badge tone="warning" className="ml-2">
                            Bayat
                          </Badge>
                        ) : null}
                      </td>
                      <td className="px-3 py-2.5 text-right tabular-nums">
                        {formatMoney(item.market_min_kurus)}
                        <span className="block text-[11px] text-ink-muted">
                          {formatInteger(item.active_competitor_count)} rakip
                        </span>
                      </td>
                      <td className="px-3 py-2.5 text-right tabular-nums">
                        <span className="font-semibold text-ink">
                          {formatMoney(item.recommended_balanced_kurus)}
                        </span>
                        <span className="block text-[11px] text-ink-muted">
                          {item.recommended_fast_kurus != null &&
                          item.recommended_margin_kurus != null
                            ? `${formatMoney(item.recommended_fast_kurus)} – ${formatMoney(item.recommended_margin_kurus)}`
                            : EMPTY_VALUE}
                        </span>
                      </td>
                      <td className="px-3 py-2.5 text-right tabular-nums">
                        <span
                          className={
                            item.scarcity_ratio >= HIGH_SCARCITY
                              ? "font-medium text-warning-fg"
                              : "text-ink"
                          }
                        >
                          {formatProbability(item.scarcity_ratio)}
                        </span>
                      </td>
                      <td className="px-3 py-2.5">
                        <RiskCell item={item} />
                      </td>
                      <td className="px-3 py-2.5">
                        <Badge
                          tone={CONFIDENCE_TONES[item.confidence_level]}
                          className="tabular-nums"
                          title={CONFIDENCE_LABELS[item.confidence_level]}
                        >
                          {formatInteger(item.confidence_score)}/100
                        </Badge>
                      </td>
                      <td className="py-2.5 pl-3">
                        {item.warning_codes.length === 0 ? (
                          <span className="text-xs text-ink-muted">
                            {EMPTY_VALUE}
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1">
                            <Badge
                              tone={
                                SEVERITY_TONES[
                                  worstSeverity(item.warning_codes) ?? "info"
                                ]
                              }
                              className="tabular-nums"
                              title={item.warning_codes
                                .map((code) => WARNING_LABELS[code])
                                .join(" · ")}
                            >
                              <AlertTriangle
                                className="h-3 w-3"
                                aria-hidden="true"
                              />
                              <span>{item.warning_codes.length}</span>
                            </Badge>
                          </span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
