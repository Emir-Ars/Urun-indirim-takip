import { Link } from "react-router";

import { useHealth, useLivez } from "../../api";
import { Badge, type BadgeTone } from "../ui/Badge";

interface StatusDescriptor {
  label: string;
  tone: BadgeTone;
  dotClass: string;
  title: string;
}

export function ApiStatusIndicator() {
  const health = useHealth();
  const livez = useLivez();

  let status: StatusDescriptor;
  if (health.isSuccess && health.data.ready) {
    status = {
      label: "API Canlı",
      tone: "success",
      dotClass: "bg-emerald-500 dark:bg-emerald-400",
      title: "Veritabanı, okuma rolü ve şema hazır (/health).",
    };
  } else if (health.isPending && livez.isPending) {
    status = {
      label: "Bağlanıyor…",
      tone: "neutral",
      dotClass: "bg-slate-400 animate-pulse",
      title: "API sağlık durumu kontrol ediliyor.",
    };
  } else if (health.isError && livez.isSuccess && livez.data.alive) {
    status = {
      label: "Hazırlanıyor",
      tone: "warning",
      dotClass: "bg-amber-500 dark:bg-amber-400",
      title: `API süreci ayakta (/livez), veritabanı hazırlığı bekleniyor. ${health.error.message}`,
    };
  } else {
    const detail =
      health.error?.message ??
      livez.error?.message ??
      "Yerel API servisine ulaşılamıyor.";
    status = {
      label: "Bağlantı Yok",
      tone: "danger",
      dotClass: "bg-rose-500 dark:bg-rose-400",
      title: detail,
    };
  }

  return (
    <Link
      to="/sistem"
      aria-label={`API durumu: ${status.label}`}
      className="inline-flex rounded-full transition-opacity hover:opacity-85"
    >
      <Badge tone={status.tone} title={status.title}>
        <span
          aria-hidden="true"
          className={`h-2 w-2 rounded-full ${status.dotClass}`}
        />
        <span>{status.label}</span>
      </Badge>
    </Link>
  );
}
