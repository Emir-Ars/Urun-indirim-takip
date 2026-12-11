import { ExternalLink, FileJson, Lock, ShieldCheck } from "lucide-react";

import type { DeliveryResponse } from "../../api/types";
import { Badge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import { EMPTY_VALUE, formatIstanbulTime } from "../../lib/format";

export interface DeliverySecurityCardProps {
  delivery: DeliveryResponse;
}

export function DeliverySecurityCard({ delivery }: DeliverySecurityCardProps) {
  const isVerifiedDelivery = delivery.mode === "delivery" && delivery.verified;
  const shortCommit = delivery.code_commit
    ? delivery.code_commit.slice(0, 12)
    : EMPTY_VALUE;

  return (
    <Card className="space-y-5">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-2">
          <ShieldCheck className="h-4 w-4 text-accent" aria-hidden="true" />
          <div>
            <h2 className="text-lg font-medium text-ink">
              Teslim Kaydı, Güvenlik Sınırları ve API Belgeleri
            </h2>
            <p className="text-xs text-ink-muted">
              Çalışan kopyanın kaynağı (/api/v1/delivery) ve salt okunur mimari
              güvenceleri.
            </p>
          </div>
        </div>
        {isVerifiedDelivery ? (
          <Badge tone="success">Teslim kopyası · Doğrulandı</Badge>
        ) : delivery.mode === "delivery" ? (
          <Badge tone="warning">Teslim modu · Doğrulanamadı</Badge>
        ) : (
          <Badge tone="info">Yerel çalışma modu</Badge>
        )}
      </div>

      {/* Teslim bilgileri */}
      {isVerifiedDelivery ? (
        <dl className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <div className="rounded-xl border border-border-subtle bg-surface p-3">
            <dt className="text-xs text-ink-muted">Veritabanı</dt>
            <dd className="mt-1 font-mono text-xs font-semibold text-ink">
              {delivery.database ?? EMPTY_VALUE}
            </dd>
          </div>
          <div className="rounded-xl border border-border-subtle bg-surface p-3">
            <dt className="text-xs text-ink-muted">Veri aktarım zamanı</dt>
            <dd className="mt-1 text-xs font-semibold text-ink tabular-nums">
              {formatIstanbulTime(delivery.captured_at, {
                includeSeconds: false,
              })}
            </dd>
          </div>
          <div className="rounded-xl border border-border-subtle bg-surface p-3">
            <dt className="text-xs text-ink-muted">Kopya hazırlanma</dt>
            <dd className="mt-1 text-xs font-semibold text-ink tabular-nums">
              {formatIstanbulTime(delivery.prepared_at, {
                includeSeconds: false,
              })}
            </dd>
          </div>
          <div className="rounded-xl border border-border-subtle bg-surface p-3">
            <dt className="text-xs text-ink-muted">Kod sürümü (commit)</dt>
            <dd
              className="mt-1 font-mono text-xs font-semibold text-ink"
              title={delivery.code_commit ?? undefined}
            >
              {shortCommit}
            </dd>
          </div>
          <div className="rounded-xl border border-border-subtle bg-surface p-3">
            <dt className="text-xs text-ink-muted">Paket SHA-256</dt>
            <dd className="mt-1 font-mono text-xs font-semibold text-ink">
              {delivery.bundle_sha256_short ?? EMPTY_VALUE}
            </dd>
          </div>
        </dl>
      ) : (
        <p className="rounded-xl border border-border-subtle bg-surface px-4 py-3 text-xs text-ink-muted">
          Bu örnek Docker teslim paketi dışında, yerel kurulum modunda
          çalışıyor. Teslim paketi aktarım zamanı, commit SHA ve paket özeti
          yalnız doğrulanmış teslim kopyalarında üretilir.
        </p>
      )}

      {/* Güvenlik rozetleri */}
      <div className="space-y-2 border-t border-border-subtle pt-4">
        <h3 className="text-xs font-semibold tracking-wide text-ink-muted uppercase">
          Mimari ve Güvenlik Güvenceleri
        </h3>
        <div className="flex flex-wrap gap-2">
          <Badge tone="neutral">
            <Lock className="h-3 w-3" aria-hidden="true" />
            <span>Salt okunur rol: fiyat_takip_api</span>
          </Badge>
          <Badge tone="neutral">REPEATABLE READ · READ ONLY</Badge>
          <Badge tone="neutral">Yalnız GET · CORS kapalı (Same-Origin)</Badge>
          <Badge tone="neutral">Arayüz doğrudan DB&apos;ye bağlanmaz</Badge>
        </div>
      </div>

      {/* Swagger UI & OpenAPI kısayolları */}
      <div className="flex flex-wrap items-center gap-3 border-t border-border-subtle pt-4">
        <a
          href="/docs"
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-1.5 rounded-xl bg-accent px-3.5 py-2 text-xs font-semibold text-accent-ink transition hover:opacity-90"
        >
          <span>Swagger UI (/docs)</span>
          <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
        </a>
        <a
          href="/openapi.json"
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-1.5 rounded-xl border border-border-subtle bg-surface px-3.5 py-2 text-xs font-medium text-ink transition hover:border-accent hover:text-accent"
        >
          <FileJson className="h-3.5 w-3.5" aria-hidden="true" />
          <span>OpenAPI Şeması (/openapi.json)</span>
        </a>
      </div>
    </Card>
  );
}
