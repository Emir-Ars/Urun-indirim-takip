import {
  Activity,
  GitCompareArrows,
  LayoutDashboard,
  Search,
  Smartphone,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Link, NavLink, Outlet } from "react-router";

import { ApiStatusIndicator } from "./ApiStatusIndicator";
import { DeliveryBadge } from "./DeliveryBadge";
import { QuickSearchModal } from "./QuickSearchModal";
import { ThemeToggle } from "./ThemeToggle";

const NAV_ITEMS = [
  { to: "/", label: "Genel Bakış", icon: LayoutDashboard, end: true },
  { to: "/karsilastir", label: "Karşılaştır", icon: GitCompareArrows },
  { to: "/sistem", label: "Sistem", icon: Activity },
] as const;

function navLinkClass({ isActive }: { isActive: boolean }): string {
  const base =
    "inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium transition-colors";
  return isActive
    ? `${base} bg-accent-soft text-accent`
    : `${base} text-ink-muted hover:bg-surface-muted hover:text-ink`;
}

export function AppShell() {
  const [searchOpen, setSearchOpen] = useState(false);

  useEffect(() => {
    function handleGlobalKeyDown(event: KeyboardEvent) {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setSearchOpen((prev) => !prev);
      }
    }
    window.addEventListener("keydown", handleGlobalKeyDown);
    return () => window.removeEventListener("keydown", handleGlobalKeyDown);
  }, []);

  return (
    <div className="flex min-h-screen flex-col bg-surface text-ink">
      <header className="sticky top-0 z-30 border-b border-border-subtle bg-surface-elevated/90 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-3 px-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-6">
            <Link
              to="/"
              className="flex items-center gap-2.5 text-base font-semibold tracking-tight text-ink"
            >
              <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-accent text-white shadow-xs">
                <Smartphone className="h-4 w-4" aria-hidden="true" />
              </span>
              <span>Telefon Fiyat Takibi</span>
            </Link>

            <nav
              aria-label="Ana gezinme"
              className="hidden items-center gap-1 md:flex"
            >
              {NAV_ITEMS.map(({ to, label, icon: Icon, ...rest }) => (
                <NavLink
                  key={to}
                  to={to}
                  end={"end" in rest ? rest.end : undefined}
                  className={navLinkClass}
                >
                  <Icon className="h-4 w-4" aria-hidden="true" />
                  <span>{label}</span>
                </NavLink>
              ))}
            </nav>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setSearchOpen(true)}
              aria-label="Hızlı telefon ara (Ctrl+K)"
              className="inline-flex h-9 items-center gap-2 rounded-lg border border-border-subtle bg-surface px-2.5 text-xs font-medium text-ink-muted transition-colors hover:bg-surface-muted hover:text-ink"
            >
              <Search className="h-3.5 w-3.5" aria-hidden="true" />
              <span className="hidden sm:inline">Telefon ara</span>
              <kbd className="hidden rounded border border-border-subtle bg-surface-elevated px-1.5 py-0.5 font-mono text-[10px] text-ink-muted lg:inline">
                Ctrl+K
              </kbd>
            </button>
            <DeliveryBadge />
            <ApiStatusIndicator />
            <ThemeToggle />
          </div>
        </div>

        <nav
          aria-label="Mobil gezinme"
          className="flex items-center gap-1 overflow-x-auto border-t border-border-subtle px-4 py-2 md:hidden"
        >
          {NAV_ITEMS.map(({ to, label, icon: Icon, ...rest }) => (
            <NavLink
              key={to}
              to={to}
              end={"end" in rest ? rest.end : undefined}
              className={navLinkClass}
            >
              <Icon className="h-4 w-4" aria-hidden="true" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>
      </header>

      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
        <Outlet />
      </main>

      <footer className="border-t border-border-subtle bg-surface-elevated/60">
        <div className="mx-auto flex max-w-7xl flex-col gap-1 px-4 py-4 text-xs text-ink-muted sm:flex-row sm:items-center sm:justify-between sm:px-6 lg:px-8">
          <span>
            Telefon Fiyat Takibi · Salt okunur fiyat analitiği arayüzü
          </span>
          <span className="tabular-nums">
            Fiyatlar TRY kuruş hassasiyetindedir · Zaman dilimi: Europe/Istanbul
          </span>
        </div>
      </footer>

      <QuickSearchModal
        open={searchOpen}
        onClose={() => setSearchOpen(false)}
      />
    </div>
  );
}
