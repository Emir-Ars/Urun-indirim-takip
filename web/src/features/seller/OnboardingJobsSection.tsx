import { AlertTriangle, RotateCcw, X } from "lucide-react";
import { useEffect, useMemo, useRef } from "react";
import { Link } from "react-router";
import { useQueryClient } from "@tanstack/react-query";

import { isActiveJob, queryKeys, useCancelJob } from "../../api";
import type { JobResponse, OnboardingTarget } from "../../api/types";
import { Badge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import { formatInteger, formatIstanbulTime } from "../../lib/format";
import {
  canCancel,
  formatStage,
  formatTarget,
  JOB_STATUS_LABELS,
  JOB_STATUS_TONES,
  visibleJobs,
  workerLooksStopped,
} from "./onboardingHelpers";

const BUTTON_CLASS =
  "inline-flex h-8 items-center gap-1.5 rounded-lg border border-border-subtle bg-surface px-2.5 text-xs font-medium text-ink transition-colors hover:bg-surface-muted disabled:cursor-not-allowed disabled:opacity-50";

export interface OnboardingJobsSectionProps {
  jobs: readonly JobResponse[];
  /** İş listesinin okunduğu an (ms). */
  readAt: number;
  onRetry: (target: OnboardingTarget) => void;
}

function JobRow({
  job,
  target,
  onRetry,
}: {
  job: JobResponse;
  target: OnboardingTarget;
  onRetry: (target: OnboardingTarget) => void;
}) {
  const cancel = useCancelJob();
  const name = formatTarget(target);
  const active = isActiveJob(job);
  return (
    <li className="space-y-2 rounded-xl bg-surface-muted/60 px-3 py-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-sm font-medium text-ink">{name}</span>
          <Badge tone={JOB_STATUS_TONES[job.status]}>
            {JOB_STATUS_LABELS[job.status]}
          </Badge>
          <span className="text-xs text-ink-muted tabular-nums">
            {active
              ? formatStage(job)
              : formatIstanbulTime(job.completed_at ?? job.created_at, {
                  includeSeconds: false,
                })}
          </span>
        </div>
        {canCancel(job) ? (
          <button
            type="button"
            aria-label={`${name} işini iptal et`}
            className={BUTTON_CLASS}
            disabled={cancel.isPending}
            onClick={() => cancel.mutate(job.id)}
          >
            <X className="h-3.5 w-3.5" aria-hidden="true" />
            <span>İptal Et</span>
          </button>
        ) : job.status === "succeeded" && job.result ? (
          <Link
            to={`/satici/${job.result.product_key}`}
            className={BUTTON_CLASS}
          >
            Telefonu Aç
          </Link>
        ) : job.status === "failed" || job.status === "cancelled" ? (
          <button
            type="button"
            aria-label={`${name} için yeniden dene`}
            className={BUTTON_CLASS}
            onClick={() => onRetry(target)}
          >
            <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Yeniden Dene</span>
          </button>
        ) : null}
      </div>
      {active ? (
        <div className="flex items-center gap-3">
          <div
            role="progressbar"
            aria-label={`${name} ilerlemesi`}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={job.progress_pct}
            className="h-1.5 w-full overflow-hidden rounded-full bg-track"
          >
            <div
              className="h-full rounded-full bg-accent transition-[width] duration-500"
              style={{ width: `${job.progress_pct}%` }}
            />
          </div>
          <span className="w-10 text-right text-xs text-ink-muted tabular-nums">
            %{formatInteger(job.progress_pct)}
          </span>
        </div>
      ) : null}
      {job.status === "succeeded" && job.result ? (
        <p className="text-xs text-ink-muted tabular-nums">
          {formatInteger(job.result.offers)} sayfada fiyat okundu ·{" "}
          {formatInteger(job.result.sold_out)} sayfa tükendi ·{" "}
          {formatInteger(job.result.errors)} sayfa okunamadı
        </p>
      ) : job.error ? (
        <p
          className={`text-xs ${active ? "text-ink-muted" : "text-danger-fg"}`}
        >
          {active
            ? `Son deneme (${formatInteger(job.attempt)}/${formatInteger(job.max_attempts)}): `
            : ""}
          {job.error.message}
        </p>
      ) : null}
      {cancel.isError ? (
        <p role="alert" className="text-xs text-danger-fg">
          İptal edilemedi: {cancel.error.message}
        </p>
      ) : null}
    </li>
  );
}

export function OnboardingJobsSection({
  jobs,
  readAt,
  onRetry,
}: OnboardingJobsSectionProps) {
  const queryClient = useQueryClient();
  const shown = useMemo(() => visibleJobs(jobs, readAt), [jobs, readAt]);

  // İş bitince yeni telefon, 30 sn'lik yenilemeyi beklemeden listelere girer.
  const succeeded = jobs
    .filter((job) => job.status === "succeeded")
    .map((job) => job.id)
    .join(",");
  const previous = useRef(succeeded);
  useEffect(() => {
    if (previous.current !== succeeded) {
      previous.current = succeeded;
      void queryClient.invalidateQueries({
        queryKey: queryKeys.sellerOverview(),
      });
      void queryClient.invalidateQueries({ queryKey: queryKeys.products() });
    }
  }, [queryClient, succeeded]);

  if (shown.length === 0) {
    return null;
  }

  return (
    <Card className="space-y-3">
      <h2 className="text-lg font-medium tracking-tight text-ink">
        Telefon Ekleme İşleri
      </h2>
      {workerLooksStopped(jobs, readAt) ? (
        <p
          role="status"
          className="flex items-start gap-2 rounded-xl bg-warning/10 px-3 py-2 text-xs text-warning-fg"
        >
          <AlertTriangle
            className="mt-0.5 h-3.5 w-3.5 shrink-0"
            aria-hidden="true"
          />
          <span>
            Ekleme süreci çalışmıyor görünüyor; iş kaybolmaz. Siteyi masaüstü
            kısayolundan açınca süreç de başlar ve sıradaki işi alır.
          </span>
        </p>
      ) : null}
      <ul aria-label="Telefon ekleme işleri" className="space-y-2">
        {shown.map((job) =>
          job.target ? (
            <JobRow
              key={job.id}
              job={job}
              target={job.target}
              onRetry={onRetry}
            />
          ) : null,
        )}
      </ul>
    </Card>
  );
}
