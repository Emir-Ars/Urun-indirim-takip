import { PackageCheck, PackageX, Server } from "lucide-react";

import { useDelivery } from "../../api";
import { formatIstanbulTime } from "../../lib/format";
import { Badge } from "../ui/Badge";

export function DeliveryBadge() {
  const { data, isSuccess } = useDelivery();

  if (!isSuccess) {
    return null;
  }

  if (data.mode === "delivery" && data.verified) {
    const captured = formatIstanbulTime(data.captured_at, {
      includeSeconds: false,
    });
    const shortCommit = data.code_commit ? data.code_commit.slice(0, 7) : "—";
    const shortBundle = data.bundle_sha256_short ?? "—";
    return (
      <Badge
        tone="info"
        title={`Docker teslim kopyası · Veri aktarımı: ${captured} · Commit: ${shortCommit} · Paket: ${shortBundle}`}
        className="hidden sm:inline-flex"
      >
        <PackageCheck className="h-3.5 w-3.5" aria-hidden="true" />
        <span className="tabular-nums">Teslim · {captured}</span>
      </Badge>
    );
  }

  if (data.mode === "delivery") {
    return (
      <Badge
        tone="warning"
        title="Teslim kopyası algılandı ancak doğrulama kaydı okunamadı."
        className="hidden sm:inline-flex"
      >
        <PackageX className="h-3.5 w-3.5" aria-hidden="true" />
        <span>Teslim (Doğrulanamadı)</span>
      </Badge>
    );
  }

  return (
    <Badge
      tone="neutral"
      title="Yerel kurulum üzerinden salt okunur veri gösteriliyor."
      className="hidden sm:inline-flex"
    >
      <Server className="h-3.5 w-3.5" aria-hidden="true" />
      <span>Yerel Kurulum</span>
    </Badge>
  );
}
