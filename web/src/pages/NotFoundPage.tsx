import { Link } from "react-router";

import { Card } from "../components/ui/Card";

export function NotFoundPage() {
  return (
    <Card className="mx-auto max-w-lg space-y-4 text-center">
      <p className="tabular-nums text-sm font-semibold text-accent">404</p>
      <h1 className="text-3xl font-medium tracking-tight text-ink sm:text-4xl">
        Sayfa bulunamadı
      </h1>
      <p className="text-sm text-ink-muted">
        Aradığınız adres bu arayüzde tanımlı değil. Üst menüden veya aşağıdaki
        bağlantıdan ana ekrana dönebilirsiniz.
      </p>
      <div>
        <Link
          to="/"
          className="inline-flex items-center rounded-lg bg-accent px-4 py-2 text-sm font-medium text-accent-ink transition-opacity hover:opacity-90"
        >
          Genel Bakışa Dön
        </Link>
      </div>
    </Card>
  );
}
