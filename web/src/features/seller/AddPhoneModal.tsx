import { AlertCircle, X } from "lucide-react";
import {
  useEffect,
  useId,
  useRef,
  useState,
  type FormEvent,
  type KeyboardEvent,
  type ReactNode,
} from "react";

import { useStartOnboarding } from "../../api";
import type { OnboardingAcceptedResponse } from "../../api/types";
import {
  buildOnboardingTarget,
  formatStorage,
  STORAGE_OPTIONS,
  type OnboardingDraft,
  type OnboardingField,
} from "./onboardingHelpers";

const INPUT_CLASS =
  "h-9 w-full rounded-lg border bg-surface px-3 text-sm text-ink placeholder:text-ink-muted/70 transition-colors focus:border-accent focus:outline-none";
const FOCUSABLE = "button:not([disabled]), input, select";

export interface AddPhoneModalProps {
  initialDraft: OnboardingDraft;
  brands: readonly string[];
  onClose: () => void;
  onAccepted: (accepted: OnboardingAcceptedResponse) => void;
}

function Field({
  label,
  error,
  hint,
  children,
}: {
  label: string;
  error?: string;
  hint?: string;
  children: (props: {
    id: string;
    "aria-invalid": true | undefined;
    "aria-describedby": string | undefined;
    className: string;
  }) => ReactNode;
}) {
  const id = useId();
  const noteId = `${id}-note`;
  return (
    <div className="space-y-1">
      <label htmlFor={id} className="text-xs font-medium text-ink-muted">
        {label}
      </label>
      {children({
        id,
        "aria-invalid": error ? true : undefined,
        "aria-describedby": error || hint ? noteId : undefined,
        className: `${INPUT_CLASS} ${error ? "border-danger" : "border-border-subtle"}`,
      })}
      {error || hint ? (
        <p
          id={noteId}
          className={
            error ? "text-xs text-danger-fg" : "text-[11px] text-ink-muted"
          }
        >
          {error ?? hint}
        </p>
      ) : null}
    </div>
  );
}

export function AddPhoneModal({
  initialDraft,
  brands,
  onClose,
  onAccepted,
}: AddPhoneModalProps) {
  const titleId = useId();
  const brandsId = useId();
  const dialogRef = useRef<HTMLFormElement | null>(null);
  const [draft, setDraft] = useState(initialDraft);
  const [showErrors, setShowErrors] = useState(false);
  // Aynı bilgilerle yinelenen gönderim (ör. zaman aşımından sonra) ikinci iş
  // açmaz; bilgi değişince yeni istek sayılır.
  const [idempotencyKey, setIdempotencyKey] = useState(() =>
    crypto.randomUUID(),
  );
  const start = useStartOnboarding();

  const { target, errors } = buildOnboardingTarget(draft);
  const errorOf = (field: OnboardingField) =>
    showErrors ? errors[field] : undefined;

  useEffect(() => {
    const opener = document.activeElement;
    dialogRef.current?.querySelector("input")?.focus();
    return () => {
      if (opener instanceof HTMLElement) opener.focus();
    };
  }, []);

  function patch(next: Partial<OnboardingDraft>) {
    setDraft((previous) => ({ ...previous, ...next }));
    setIdempotencyKey(crypto.randomUUID());
    start.reset();
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (!target) {
      setShowErrors(true);
      return;
    }
    start.mutate({ target, idempotencyKey }, { onSuccess: onAccepted });
  }

  function handleKeyDown(event: KeyboardEvent) {
    if (event.key === "Escape") {
      event.preventDefault();
      onClose();
      return;
    }
    if (event.key !== "Tab") {
      return;
    }
    // Odak pencerenin dışına, arkadaki sayfaya çıkmaz.
    const items =
      dialogRef.current?.querySelectorAll<HTMLElement>(FOCUSABLE) ?? [];
    const first = items[0];
    const last = items[items.length - 1];
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last?.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first?.focus();
    }
  }

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby={titleId}
      onKeyDown={handleKeyDown}
      className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-slate-950/50 px-4 py-16 backdrop-blur-xs"
    >
      <form
        ref={dialogRef}
        noValidate
        onSubmit={handleSubmit}
        className="w-full max-w-lg space-y-4 rounded-2xl border border-border-subtle bg-surface-elevated p-5 shadow-2xl"
      >
        <div className="flex items-start justify-between gap-3">
          <div>
            <h2
              id={titleId}
              className="text-lg font-medium tracking-tight text-ink"
            >
              Telefon Ekle
            </h2>
            <p className="mt-0.5 text-xs text-ink-muted">
              Trendyol ve Hepsiburada'da aranır, bulunursa takibe alınır.
              Genellikle birkaç dakika sürer.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Pencereyi kapat"
            className="rounded-lg p-1 text-ink-muted hover:bg-surface-muted hover:text-ink"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Marka" error={errorOf("brand")}>
            {(props) => (
              <input
                {...props}
                type="text"
                list={brandsId}
                autoComplete="off"
                placeholder="ör. Samsung"
                value={draft.brand}
                onChange={(event) => patch({ brand: event.target.value })}
              />
            )}
          </Field>
          <datalist id={brandsId}>
            {brands.map((brand) => (
              <option key={brand} value={brand} />
            ))}
          </datalist>
          <Field label="Depolama" error={errorOf("storage")}>
            {(props) => (
              <select
                {...props}
                value={draft.storage}
                onChange={(event) => patch({ storage: event.target.value })}
              >
                <option value="">Seçin</option>
                {STORAGE_OPTIONS.map((gb) => (
                  <option key={gb} value={gb}>
                    {formatStorage(gb)}
                  </option>
                ))}
              </select>
            )}
          </Field>
        </div>
        <Field
          label="Model"
          error={errorOf("model")}
          hint="Mağazalardaki tam adıyla yazın; kapasite ve renk eklemeyin."
        >
          {(props) => (
            <input
              {...props}
              type="text"
              autoComplete="off"
              placeholder="ör. Galaxy A56"
              value={draft.model}
              onChange={(event) => patch({ model: event.target.value })}
            />
          )}
        </Field>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field
            label="Ağ (isteğe bağlı)"
            hint="Aynı adla hem 4G hem 5G satılan modellerde seçin."
          >
            {(props) => (
              <select
                {...props}
                value={draft.network}
                onChange={(event) =>
                  patch({
                    network: event.target.value as OnboardingDraft["network"],
                  })
                }
              >
                <option value="">Belirtme</option>
                <option value="4G">4G</option>
                <option value="5G">5G</option>
              </select>
            )}
          </Field>
          <Field
            label="Hariç tutulacak ifadeler (isteğe bağlı)"
            error={errorOf("excludeTerms")}
            hint="Virgülle ayırın. ör. Reno 12 eklerken “F” yazarsanız Reno 12 F alınmaz."
          >
            {(props) => (
              <input
                {...props}
                type="text"
                autoComplete="off"
                value={draft.excludeTerms}
                onChange={(event) =>
                  patch({ excludeTerms: event.target.value })
                }
              />
            )}
          </Field>
        </div>

        {start.isError ? (
          <p
            role="alert"
            className="flex items-start gap-2 rounded-xl bg-danger/10 px-3 py-2 text-xs text-danger-fg"
          >
            <AlertCircle
              className="mt-0.5 h-3.5 w-3.5 shrink-0"
              aria-hidden="true"
            />
            <span>{start.error.message}</span>
          </p>
        ) : null}

        <div className="flex justify-end gap-2">
          <button
            type="button"
            onClick={onClose}
            className="h-9 rounded-lg border border-border-subtle bg-surface px-4 text-sm font-medium text-ink transition-colors hover:bg-surface-muted"
          >
            Vazgeç
          </button>
          <button
            type="submit"
            disabled={start.isPending}
            className="h-9 rounded-lg bg-accent px-4 text-sm font-medium text-accent-ink transition-opacity hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {start.isPending ? "Gönderiliyor…" : "Aramayı Başlat"}
          </button>
        </div>
      </form>
    </div>
  );
}
