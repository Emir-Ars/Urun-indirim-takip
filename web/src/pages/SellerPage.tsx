import { ArrowLeft } from "lucide-react";
import { useCallback, useMemo, useState } from "react";
import { Link, useParams } from "react-router";

import {
  useSellerOverview,
  useSellerPricingAdvice,
  type SellerPricingAdviceQuery,
  type SellerPricingAdviceResponse,
} from "../api";
import { Badge } from "../components/ui/Badge";
import { Card } from "../components/ui/Card";
import { ErrorNotice } from "../features/overview/ProductBadges";
import { CompetitorStripChart } from "../features/seller/CompetitorStripChart";
import { PricingSimulatorForm } from "../features/seller/PricingSimulatorForm";
import { RiskAndConfidenceCard } from "../features/seller/RiskAndConfidenceCard";
import { SellerOverviewSection } from "../features/seller/SellerOverviewSection";
import { sameSellerQuery } from "../features/seller/sellerHelpers";
import { StrategyBandsSection } from "../features/seller/StrategyBandsSection";
import {
  formatIstanbulTime,
  formatProductName,
  STATE_LABELS,
} from "../lib/format";

interface QueryState {
  productKey: string;
  query: SellerPricingAdviceQuery;
}

interface LastAdvice {
  productKey: string;
  data: SellerPricingAdviceResponse;
}

function AdviceSkeleton() {
  return (
    <div aria-label="Fiyat önerisi yükleniyor" className="space-y-6">
      <Card className="grid gap-4 lg:grid-cols-3">
        {Array.from({ length: 3 }, (_, index) => (
          <div
            key={index}
            className="h-56 animate-pulse rounded-xl bg-surface-muted"
          />
        ))}
      </Card>
      <Card className="h-64 animate-pulse bg-surface-muted/40">
        <span className="sr-only">Rakip grafiği yükleniyor</span>
      </Card>
    </div>
  );
}

export function SellerPage() {
  const { productKey: routeKey = "" } = useParams();
  const overview = useSellerOverview();

  const defaultKey = useMemo(() => {
    const items = overview.data?.items ?? [];
    const ready = items.find((item) => item.recommended_balanced_kurus != null);
    return (ready ?? items[0])?.product.product_key ?? "";
  }, [overview.data?.items]);

  const selectedKey = routeKey || defaultKey;

  const [queryState, setQueryState] = useState<QueryState>({
    productKey: "",
    query: {},
  });
  // Simülatör girdileri yalnız girildikleri telefona aittir.
  const activeQuery =
    queryState.productKey === selectedKey ? queryState.query : {};

  const advice = useSellerPricingAdvice(selectedKey, activeQuery, {
    enabled: selectedKey.length > 0,
  });

  // 422 gibi bir hatada aynı telefonun son geçerli sonucu ekranda kalır.
  const [lastAdvice, setLastAdvice] = useState<LastAdvice | null>(null);
  if (advice.data && advice.data !== lastAdvice?.data) {
    setLastAdvice({ productKey: selectedKey, data: advice.data });
  }
  const shownAdvice =
    advice.data ??
    (lastAdvice?.productKey === selectedKey ? lastAdvice.data : undefined);

  const handleQueryChange = useCallback(
    (query: SellerPricingAdviceQuery) => {
      setQueryState((prev) =>
        prev.productKey === selectedKey && sameSellerQuery(prev.query, query)
          ? prev
          : { productKey: selectedKey, query },
      );
    },
    [selectedKey],
  );

  const selectedItem = overview.data?.items.find(
    (item) => item.product.product_key === selectedKey,
  );
  const productName = shownAdvice
    ? formatProductName(shownAdvice.product)
    : selectedItem
      ? formatProductName(selectedItem.product)
      : selectedKey;

  const error = advice.isError ? advice.error : null;
  const isNotFound =
    error != null &&
    (error.status === 404 || error.code === "product_not_found");
  const isInvalidRequest =
    error != null && (error.status === 422 || error.code === "invalid_request");

  return (
    <div className="space-y-6">
      <div className="space-y-1">
        <h1 className="text-3xl font-medium tracking-tight text-ink sm:text-4xl">
          Satıcı Karar Paneli
        </h1>
        <p className="text-sm text-ink-muted">
          Rakip fiyatları, kıtlık ve gölge düşüş sinyaliyle üç bantlı fiyat
          önerisi; maliyet ve tarifeyle başabaş ve kâr simülasyonu.
        </p>
      </div>

      {overview.isError ? (
        <ErrorNotice
          title="Satıcı özeti yüklenemedi"
          error={overview.error}
          onRetry={() => {
            void overview.refetch();
          }}
        />
      ) : (
        <SellerOverviewSection
          overview={overview.data}
          isPending={overview.isPending}
          selectedKey={selectedKey || null}
        />
      )}

      {!selectedKey ? (
        overview.isSuccess ? (
          <Card>
            <p className="text-sm text-ink-muted">
              Simülatörde gösterilecek etkin telefon bulunmuyor.
            </p>
          </Card>
        ) : null
      ) : isNotFound ? (
        <Card className="mx-auto max-w-lg space-y-4 text-center">
          <p className="tabular-nums text-sm font-semibold text-accent">404</p>
          <h2 className="text-2xl font-medium tracking-tight text-ink">
            Telefon bulunamadı
          </h2>
          <p className="text-sm text-ink-muted">
            <code className="rounded bg-surface-muted px-1.5 py-0.5 font-mono text-xs text-ink">
              {selectedKey}
            </code>{" "}
            anahtarına karşılık gelen etkin bir telefon kaydı bulunamadı.
          </p>
          <div>
            <Link
              to="/satici"
              className="inline-flex items-center gap-1.5 rounded-lg bg-accent px-4 py-2 text-sm font-medium text-accent-ink transition-opacity hover:opacity-90"
            >
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
              <span>Satıcı Paneline Dön</span>
            </Link>
          </div>
        </Card>
      ) : (
        <section
          aria-label="Seçili telefon fiyat simülasyonu"
          className="space-y-6"
        >
          <div className="flex flex-wrap items-end justify-between gap-2 border-b border-border-subtle pb-3">
            <div className="space-y-1">
              <p className="text-xs font-medium tracking-wide text-ink-muted uppercase">
                Seçili telefon
              </p>
              <h2 className="text-2xl font-medium tracking-tight text-ink">
                {productName}
              </h2>
            </div>
            {shownAdvice ? (
              <div className="flex flex-wrap items-center gap-2 text-xs text-ink-muted tabular-nums">
                <Badge
                  tone={shownAdvice.state === "offer" ? "success" : "neutral"}
                >
                  {STATE_LABELS[shownAdvice.state]}
                </Badge>
                <span>
                  Hesap:{" "}
                  {formatIstanbulTime(shownAdvice.generated_at, {
                    includeSeconds: false,
                  })}
                </span>
              </div>
            ) : null}
          </div>

          <PricingSimulatorForm
            key={selectedKey}
            productName={productName}
            tariff={shownAdvice?.applied_tariff}
            apiError={isInvalidRequest ? error : null}
            isFetching={advice.isFetching}
            onQueryChange={handleQueryChange}
          />

          {shownAdvice ? (
            <>
              <StrategyBandsSection advice={shownAdvice} />
              <CompetitorStripChart advice={shownAdvice} />
              <RiskAndConfidenceCard
                risk={shownAdvice.risk_signal}
                confidence={shownAdvice.confidence}
                warnings={shownAdvice.warnings}
              />
            </>
          ) : error && !isInvalidRequest ? (
            <ErrorNotice
              title="Fiyat önerisi yüklenemedi"
              error={error}
              onRetry={() => {
                void advice.refetch();
              }}
            />
          ) : error ? (
            <ErrorNotice title="Fiyat önerisi hesaplanamadı" error={error} />
          ) : (
            <AdviceSkeleton />
          )}

          {shownAdvice && error && !isInvalidRequest ? (
            <ErrorNotice
              title="Son değişiklik hesaplanamadı; önceki sonuç gösteriliyor"
              error={error}
              onRetry={() => {
                void advice.refetch();
              }}
            />
          ) : null}
        </section>
      )}
    </div>
  );
}
