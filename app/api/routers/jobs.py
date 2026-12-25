"""Telefon ekleme isteği ve iş kuyruğu uçları.

API işi yalnız kuyruğa yazar ve hemen döner; pazaryerine istek atmaz. İşleri
ayrı worker süreci çalıştırır.
"""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request
from starlette.responses import Response

from app.api.portfolio_schemas import (
    JobErrorResponse,
    JobResponse,
    JobResultResponse,
    JobsResponse,
    JobStatus,
    OnboardingAcceptedResponse,
    OnboardingTarget,
)
from app.api.routers.deps import (
    APIProblem,
    problem_responses,
    require_local_origin,
    seller_connection,
)
from app.database import seller_store as store

TAG = "İşler"
JOBS_PATH = "/api/v1/jobs"
POLL_SECONDS = 3

router = APIRouter(
    tags=[TAG],
    dependencies=[Depends(require_local_origin)],
    responses=problem_responses(403),
)

IdempotencyKey = Annotated[
    str,
    Header(
        pattern=r"^[A-Za-z0-9_-]{8,128}$",
        description="İstemcinin her yeni istek için ürettiği tekil değer (ör. UUID)",
    ),
]


def _job_response(job: store.ScrapeJob) -> JobResponse:
    return JobResponse(
        id=job.id,
        job_type=job.job_type,
        status=job.status,
        stage=job.stage,
        progress_pct=job.progress_pct,
        attempt=job.attempt,
        max_attempts=job.max_attempts,
        cancel_requested=job.cancel_requested_at is not None,
        target=(
            OnboardingTarget.model_validate(job.payload)
            if job.job_type == "onboard_product"
            else None
        ),
        result=(
            JobResultResponse.model_validate(job.result)
            if job.result is not None
            else None
        ),
        error=(
            JobErrorResponse.model_validate(job.problem_detail)
            if job.problem_detail is not None
            else None
        ),
        created_at=job.created_at,
        started_at=job.started_at,
        completed_at=job.completed_at,
    )


def _job_not_found() -> APIProblem:
    return APIProblem(404, "job_not_found", "İş bulunamadı.")


@router.post(
    "/api/v1/seller/onboarding-jobs",
    status_code=202,
    response_model=OnboardingAcceptedResponse,
    responses=problem_responses(409),
    summary="Yeni telefon ekleme işi başlat",
    description=(
        "Telefonu arayıp ilk fiyatlarını toplayacak işi kuyruğa yazar ve hemen "
        "döner; ilerleme `Location` adresinden izlenir. Aynı `Idempotency-Key` "
        "24 saat boyunca aynı işi döndürür. Telefonun aktif işi varsa yeni iş "
        "yerine o iş döner; telefon zaten katalogdaysa ya da katalogda "
        "kapatılmışsa 409 verilir."
    ),
)
def create_onboarding_job(
    request: Request,
    response: Response,
    body: OnboardingTarget,
    idempotency_key: IdempotencyKey,
) -> OnboardingAcceptedResponse:
    try:
        with seller_connection(request) as conn:
            result = store.enqueue_onboarding(
                conn, body.model_dump(mode="json"), idempotency_key
            )
    except store.ProductTracked:
        raise APIProblem(
            409, "product_already_tracked", "Bu telefon zaten katalogda."
        ) from None
    except store.ProductInactive:
        raise APIProblem(
            409, "product_inactive", "Bu telefon katalogda kapatılmış."
        ) from None
    except store.JobCancelling:
        raise APIProblem(
            409,
            "job_cancelling",
            "Bu telefonun önceki işi iptal ediliyor; biraz sonra yeniden deneyin.",
        ) from None
    except store.IdempotencyMismatch:
        raise APIProblem(
            409,
            "idempotency_key_reused",
            "Idempotency-Key daha önce farklı bir istekle kullanılmış.",
        ) from None
    except store.IdempotencyInFlight:
        raise APIProblem(
            409, "idempotency_in_progress", "Aynı istek şu anda işleniyor."
        ) from None
    response.headers["Location"] = f"{JOBS_PATH}/{result.job.id}"
    response.headers["Retry-After"] = str(POLL_SECONDS)
    return OnboardingAcceptedResponse(
        job=_job_response(result.job), created=result.created
    )


@router.get(JOBS_PATH, response_model=JobsResponse, summary="Son işler")
def list_jobs(
    request: Request,
    status: Annotated[JobStatus | None, Query(description="İş durumu")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> JobsResponse:
    with seller_connection(request) as conn:
        jobs = store.list_jobs(conn, status, limit)
    return JobsResponse(items=tuple(_job_response(job) for job in jobs))


@router.get(JOBS_PATH + "/{job_id}", response_model=JobResponse, summary="İşin durumu")
def read_job(request: Request, job_id: UUID) -> JobResponse:
    try:
        with seller_connection(request) as conn:
            job = store.read_job(conn, job_id)
    except store.JobNotFound:
        raise _job_not_found() from None
    return _job_response(job)


@router.post(
    JOBS_PATH + "/{job_id}/cancel",
    response_model=JobResponse,
    responses=problem_responses(409),
    summary="İşi iptal et",
    description=(
        "Bekleyen iş hemen iptal olur. Çalışan işte `cancel_requested` true olur "
        "ve iş güvenli bir noktada durur. Bitmiş iş için 409 döner."
    ),
)
def cancel_job(request: Request, job_id: UUID) -> JobResponse:
    try:
        with seller_connection(request) as conn:
            job = store.cancel_job(conn, job_id)
    except store.JobNotFound:
        raise _job_not_found() from None
    except store.JobFinished:
        raise APIProblem(
            409, "job_finished", "İş zaten bitmiş; iptal edilemez."
        ) from None
    return _job_response(job)
