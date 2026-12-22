import {
  AlertCircle,
  ChevronDown,
  RotateCcw,
  SlidersHorizontal,
} from "lucide-react";
import { useEffect, useId, useMemo, useState, type ReactNode } from "react";

import type { ApiError } from "../../api";
import type {
  SellerPricingAdviceQuery,
  SellerTariffResponse,
} from "../../api/types";
import { Card } from "../../components/ui/Card";
import { formatMoney } from "../../lib/format";
import {
  buildSimulatorQuery,
  COMMISSION_MARGIN_ERROR,
  EMPTY_SIMULATOR_DRAFT,
  formatRateForInput,
  SIMULATOR_PLATFORMS,
  type SimulatorDraft,
  type SimulatorField,
} from "./sellerHelpers";

export const SIMULATOR_DEBOUNCE_MS = 300;

const INPUT_CLASS =
  "h-9 w-full rounded-lg border bg-surface px-3 text-sm text-ink tabular-nums placeholder:text-ink-muted/70 transition-colors focus:outline-none";

export interface PricingSimulatorFormProps {
  productName: string;
  tariff: SellerTariffResponse | undefined;
  apiError: ApiError | null;
  isFetching: boolean;
  onQueryChange: (query: SellerPricingAdviceQuery) => void;
  /** Kayıtlı portföy değerleri; verilmezse form boş açılır. */
  initialDraft?: SimulatorDraft;
  /** Formun altındaki kaydetme alanı; geçerli sorguyla çizilir. */
  renderFooter?: (
    query: SellerPricingAdviceQuery,
    hasErrors: boolean,
  ) => ReactNode;
}

function kurusPlaceholder(kurus: number | undefined): string {
  return kurus != null ? formatMoney(kurus).replace(" TL", "") : "";
}

function TextField({
  label,
  value,
  onChange,
  placeholder,
  suffix,
  error,
  hint,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  suffix: string;
  error?: string;
  hint?: ReactNode;
}) {
  const id = useId();
  const errorId = `${id}-error`;
  return (
    <div className="space-y-1">
      <label htmlFor={id} className="text-xs font-medium text-ink-muted">
        {label}
      </label>
      <div className="relative">
        <input
          id={id}
          type="text"
          inputMode="decimal"
          autoComplete="off"
          value={value}
          placeholder={placeholder}
          onChange={(event) => onChange(event.target.value)}
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? errorId : undefined}
          className={`${INPUT_CLASS} pr-10 ${
            error
              ? "border-danger focus:border-danger"
              : "border-border-subtle focus:border-accent"
          }`}
        />
        <span className="pointer-events-none absolute top-1/2 right-3 -translate-y-1/2 text-xs text-ink-muted">
          {suffix}
        </span>
      </div>
      {error ? (
        <p id={errorId} className="text-xs text-danger-fg">
          {error}
        </p>
      ) : hint ? (
        <p className="text-[11px] text-ink-muted">{hint}</p>
      ) : null}
    </div>
  );
}

function CheckField({
  label,
  checked,
  onChange,
  hint,
}: {
  label: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
  hint?: string;
}) {
  return (
    <label className="flex items-start gap-2 text-sm text-ink">
      <input
        type="checkbox"
        checked={checked}
        onChange={(event) => onChange(event.target.checked)}
        className="mt-0.5 h-4 w-4 accent-[var(--accent)]"
      />
      <span>
        {label}
        {hint ? (
          <span className="block text-[11px] text-ink-muted">{hint}</span>
        ) : null}
      </span>
    </label>
  );
}

export function PricingSimulatorForm({
  productName,
  tariff,
  apiError,
  isFetching,
  onQueryChange,
  initialDraft = EMPTY_SIMULATOR_DRAFT,
  renderFooter,
}: PricingSimulatorFormProps) {
  const [draft, setDraft] = useState<SimulatorDraft>(initialDraft);
  const [advancedOpen, setAdvancedOpen] = useState(false);

  const { query, errors } = useMemo(() => buildSimulatorQuery(draft), [draft]);
  const hasErrors = Object.keys(errors).length > 0;

  useEffect(() => {
    if (hasErrors) {
      return;
    }
    const timer = window.setTimeout(() => {
      onQueryChange(query);
    }, SIMULATOR_DEBOUNCE_MS);
    return () => window.clearTimeout(timer);
  }, [hasErrors, onQueryChange, query]);

  function patch(next: Partial<SimulatorDraft>) {
    setDraft((prev) => ({ ...prev, ...next }));
  }

  function fieldError(field: SimulatorField): string | undefined {
    return errors[field];
  }

  function handleReset() {
    // Portföydeki telefonda kayıtlı değerlere, diğerlerinde boş forma döner.
    setDraft(initialDraft);
    setAdvancedOpen(false);
    onQueryChange(buildSimulatorQuery(initialDraft).query);
  }

  const isInvalidRequest =
    apiError != null &&
    (apiError.code === "invalid_request" || apiError.status === 422);

  return (
    <Card className="space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h2 className="flex items-center gap-2 text-lg font-medium tracking-tight text-ink">
            <SlidersHorizontal
              className="h-4 w-4 text-accent"
              aria-hidden="true"
            />
            <span>Fiyat Simülatörü</span>
          </h2>
          <p className="mt-0.5 text-xs text-ink-muted">
            {productName} · Değerler KDV dahildir; boş alanlarda platform
            varsayılanı kullanılır
            {isFetching ? " · Hesaplanıyor…" : ""}
          </p>
        </div>
        <button
          type="button"
          onClick={handleReset}
          className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-border-subtle bg-surface px-3 text-xs font-medium text-ink transition-colors hover:bg-surface-muted"
        >
          <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
          <span>
            {initialDraft === EMPTY_SIMULATOR_DRAFT
              ? "Varsayılana Sıfırla"
              : "Kayıtlı Değerlere Dön"}
          </span>
        </button>
      </div>

      <div
        role="group"
        aria-label="Platform seçimi"
        className="inline-flex rounded-lg border border-border-subtle bg-surface p-0.5"
      >
        {SIMULATOR_PLATFORMS.map((item) => (
          <button
            key={item.value || "all"}
            type="button"
            onClick={() => patch({ platform: item.value })}
            aria-pressed={draft.platform === item.value}
            className={`rounded-md px-3 py-1 text-xs font-medium transition-colors ${
              draft.platform === item.value
                ? "bg-accent text-accent-ink"
                : "text-ink-muted hover:text-ink"
            }`}
          >
            {item.label}
          </button>
        ))}
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <TextField
          label="Alış maliyeti (KDV dahil)"
          value={draft.cost}
          onChange={(value) => patch({ cost: value })}
          placeholder="ör. 45.000"
          suffix="TL"
          error={fieldError("cost")}
          hint="Girilirse başabaş ve kâr hesaplanır"
        />
        <TextField
          label="Hedef satış fiyatı"
          value={draft.target}
          onChange={(value) => patch({ target: value })}
          placeholder="ör. 52.999,99"
          suffix="TL"
          error={fieldError("target")}
          hint="Bu fiyattaki ekonomi ayrıca gösterilir"
        />
        <TextField
          label="Hedef net marj"
          value={draft.margin}
          onChange={(value) => patch({ margin: value })}
          placeholder={tariff ? formatRateForInput(tariff.min_net_margin) : "0"}
          suffix="%"
          error={fieldError("margin")}
        />
      </div>

      <div className="rounded-xl border border-border-subtle">
        <button
          type="button"
          onClick={() => setAdvancedOpen((prev) => !prev)}
          aria-expanded={advancedOpen}
          className="flex w-full items-center justify-between px-3 py-2 text-left text-sm font-medium text-ink"
        >
          <span>Gelişmiş Tarife Ayarları</span>
          <ChevronDown
            className={`h-4 w-4 text-ink-muted transition-transform ${advancedOpen ? "rotate-180" : ""}`}
            aria-hidden="true"
          />
        </button>
        {advancedOpen ? (
          <div className="space-y-4 border-t border-border-subtle p-3">
            <p className="text-[11px] text-ink-muted">
              Uygulanan tarife:{" "}
              <span className="font-mono">{tariff?.tariff_key ?? "—"}</span>
              {tariff
                ? ` · etkin komisyon %${formatRateForInput(tariff.effective_commission_rate)} · stopaj %${formatRateForInput(tariff.withholding_rate)} · KDV %${formatRateForInput(tariff.vat_rate)}`
                : ""}
            </p>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <TextField
                label="Komisyon oranı"
                value={draft.commission}
                onChange={(value) => patch({ commission: value })}
                placeholder={
                  tariff ? formatRateForInput(tariff.commission_rate) : ""
                }
                suffix="%"
                error={fieldError("commission")}
              />
              <TextField
                label="Kargo (KDV dahil)"
                value={draft.shipping}
                onChange={(value) => patch({ shipping: value })}
                placeholder={kurusPlaceholder(tariff?.shipping_inc_vat_kurus)}
                suffix="TL"
                error={fieldError("shipping")}
              />
              <TextField
                label="Hizmet bedeli (KDV dahil)"
                value={draft.serviceFee}
                onChange={(value) => patch({ serviceFee: value })}
                placeholder={kurusPlaceholder(
                  tariff?.service_fee_inc_vat_kurus,
                )}
                suffix="TL"
                error={fieldError("serviceFee")}
              />
              <TextField
                label="İade riski"
                value={draft.returnRisk}
                onChange={(value) => patch({ returnRisk: value })}
                placeholder={
                  tariff ? formatRateForInput(tariff.return_risk_rate) : "0"
                }
                suffix="%"
                error={fieldError("returnRisk")}
              />
            </div>
            <div className="grid gap-3 sm:grid-cols-3">
              <CheckField
                label="Komisyon KDV dahil fiyata uygulanır"
                checked={
                  draft.commissionIncludesVat ??
                  tariff?.commission_includes_vat ??
                  true
                }
                onChange={(checked) =>
                  patch({ commissionIncludesVat: checked })
                }
              />
              <CheckField
                label="Aynı gün kargo"
                checked={draft.sameDay}
                onChange={(checked) => patch({ sameDay: checked })}
                hint="Trendyol'da hizmet bedeli indirimi"
              />
              <CheckField
                label="Yenilenmiş ürün"
                checked={draft.refurbished}
                onChange={(checked) => patch({ refurbished: checked })}
                hint="40.000 TL kredi eşiği uyarısı verilmez"
              />
            </div>
          </div>
        ) : null}
      </div>

      {hasErrors ? (
        <p
          role="alert"
          className="flex items-start gap-2 rounded-xl bg-danger/10 px-3 py-2 text-xs text-danger-fg"
        >
          <AlertCircle
            className="mt-0.5 h-3.5 w-3.5 shrink-0"
            aria-hidden="true"
          />
          <span>
            Hatalı alanlar düzeltilene kadar son geçerli hesap gösterilir.
          </span>
        </p>
      ) : isInvalidRequest ? (
        <div
          role="alert"
          className="flex items-start gap-2 rounded-xl bg-danger/10 px-3 py-2 text-xs text-danger-fg"
        >
          <AlertCircle
            className="mt-0.5 h-3.5 w-3.5 shrink-0"
            aria-hidden="true"
          />
          <div className="space-y-0.5">
            <p className="font-semibold">Girilen değerler kabul edilmedi.</p>
            <p>{COMMISSION_MARGIN_ERROR}</p>
          </div>
        </div>
      ) : null}

      {renderFooter?.(query, hasErrors)}
    </Card>
  );
}
