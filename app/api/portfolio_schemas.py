"""Satıcı portföyü, uyarı ve iş uçlarının istek ve cevap sözleşmeleri."""

import re
from typing import Annotated, Any, Literal, Self
from uuid import UUID

from pydantic import AfterValidator, Field, FiniteFloat, model_validator

from app.api.schemas import APIModel, SellerStrategy, UTCDateTime
from app.contracts import Key, Product

# Tutarlar `integer` sütunlarda saklanır.
MAX_KURUS = 2**31 - 1
MAX_FEE_KURUS = 10_000_000


def _four_decimals(value: float) -> float:
    # Sütun numeric(5,4): fazlası sessizce yuvarlanıp istemciye farklı dönerdi.
    rounded = round(value, 4)
    if abs(rounded - value) > 1e-9:
        raise ValueError("Oran en çok 4 ondalık basamak içermeli")
    return rounded


def _phone_text(value: str) -> str:
    text = " ".join(value.split())
    if not re.fullmatch(r"[^\W_](?:[^\W_]|[ .+\-()/&'])*", text):
        raise ValueError("Yalnız harf, rakam ve . + - ( ) / & ' kullanılabilir")
    return text


def _model_text(value: str) -> str:
    text = _phone_text(value)
    if re.search(r"\d\s*(?:gb|tb)\b", text, re.IGNORECASE):
        raise ValueError("Kapasite model adına değil, storage_gb alanına yazılmalı")
    return text


StoredPrice = Annotated[
    int, Field(gt=0, le=MAX_KURUS, description="TRY kuruş, KDV dahil")
]
StoredFee = Annotated[
    int, Field(ge=0, le=MAX_FEE_KURUS, description="TRY kuruş, KDV dahil")
]
HalfRate = Annotated[FiniteFloat, Field(ge=0, le=0.5), AfterValidator(_four_decimals)]
ReturnRate = Annotated[FiniteFloat, Field(ge=0, le=0.3), AfterValidator(_four_decimals)]
PhoneText = Annotated[
    str, Field(min_length=1, max_length=40), AfterValidator(_phone_text)
]
ModelText = Annotated[
    str, Field(min_length=1, max_length=80), AfterValidator(_model_text)
]
AlertStatus = Literal["open", "dismissed", "resolved"]
JobStatus = Literal["queued", "running", "succeeded", "failed", "cancelled"]


class SellerListingCreate(APIModel):
    """Verilmeyen kargo, hizmet bedeli ve KDV seçimi platform tarifesinden dolar."""

    product_key: Key = Field(max_length=128)
    target_price_kurus: StoredPrice
    platform: Key | None = Field(default=None, max_length=32)
    cost_inc_vat_kurus: StoredPrice | None = None
    commission_rate_override: HalfRate | None = Field(
        default=None, description="Verilmezse platform varsayılanı kullanılır"
    )
    commission_includes_vat: bool | None = None
    shipping_inc_vat_kurus: StoredFee | None = None
    service_fee_inc_vat_kurus: StoredFee | None = None
    is_same_day_ship: bool = False
    return_risk_rate: ReturnRate = 0.0
    min_net_margin: HalfRate = 0.0
    strategy_mode: SellerStrategy = "balanced"
    is_refurbished: bool = False


class SellerListingUpdate(APIModel):
    """Yalnız gönderilen alanlar değişir; `null` yalnız boş olabilen alanı siler."""

    target_price_kurus: StoredPrice | None = None
    platform: Key | None = Field(default=None, max_length=32)
    cost_inc_vat_kurus: StoredPrice | None = None
    commission_rate_override: HalfRate | None = None
    commission_includes_vat: bool | None = None
    shipping_inc_vat_kurus: StoredFee | None = None
    service_fee_inc_vat_kurus: StoredFee | None = None
    is_same_day_ship: bool | None = None
    return_risk_rate: ReturnRate | None = None
    min_net_margin: HalfRate | None = None
    strategy_mode: SellerStrategy | None = None
    is_refurbished: bool | None = None

    @model_validator(mode="after")
    def meaningful_change(self) -> Self:
        clearable = {"platform", "cost_inc_vat_kurus", "commission_rate_override"}
        if not self.model_fields_set:
            raise ValueError("En az bir alan gönderilmeli")
        if any(
            getattr(self, name) is None for name in self.model_fields_set - clearable
        ):
            raise ValueError("Bu alan boş bırakılamaz")
        return self

    def changes(self) -> dict[str, Any]:
        return {name: getattr(self, name) for name in sorted(self.model_fields_set)}


class SellerListingResponse(APIModel):
    id: Annotated[int, Field(gt=0)]
    version: Annotated[int, Field(gt=0)] = Field(
        description='Değiştirme ve silmede `If-Match: "<version>"` olarak gönderilir'
    )
    product: Product
    platform: str | None
    target_price_kurus: StoredPrice
    cost_inc_vat_kurus: StoredPrice | None
    commission_rate_override: Annotated[FiniteFloat, Field(ge=0, le=0.5)] | None
    commission_includes_vat: bool
    shipping_inc_vat_kurus: StoredFee
    service_fee_inc_vat_kurus: StoredFee
    is_same_day_ship: bool
    return_risk_rate: Annotated[FiniteFloat, Field(ge=0, le=0.3)]
    min_net_margin: Annotated[FiniteFloat, Field(ge=0, le=0.5)]
    strategy_mode: SellerStrategy
    is_refurbished: bool
    created_at: UTCDateTime
    updated_at: UTCDateTime


class SellerListingsResponse(APIModel):
    items: tuple[SellerListingResponse, ...] = Field(description="Son değişen önce")


class SellerAlertUpdate(APIModel):
    status: Literal["dismissed"]


class SellerAlertResponse(APIModel):
    id: Annotated[int, Field(gt=0)]
    listing_id: int | None
    product_key: str | None
    alert_type: str = Field(min_length=1)
    severity: Literal["info", "warning", "critical"]
    payload: dict[str, Any]
    status: AlertStatus
    created_at: UTCDateTime
    resolved_at: UTCDateTime | None


class SellerAlertsResponse(APIModel):
    items: tuple[SellerAlertResponse, ...] = Field(description="En yeni önce")


class OnboardingTarget(APIModel):
    brand: PhoneText
    model: ModelText
    storage_gb: Literal[16, 32, 64, 128, 256, 512, 1024, 2048]
    network: Literal["4G", "5G"] | None = Field(
        default=None, description="Aynı adlı 4G/5G modelleri ayırmak için"
    )
    exclude_terms: list[PhoneText] = Field(
        default_factory=list,
        max_length=10,
        description='Başlığında geçerse elenecek ifadeler (ör. "5G")',
    )


class JobErrorResponse(APIModel):
    code: str = Field(min_length=1, description="Sabit hata kodu")
    message: str = Field(min_length=1, description="Satıcıya gösterilecek neden")


class JobResultResponse(APIModel):
    product_key: Key = Field(description="Eklenen veya yenilenen telefon")
    run_id: Annotated[int, Field(gt=0)]
    offers: Annotated[int, Field(ge=0, description="Fiyat okunan sayfa")]
    sold_out: Annotated[int, Field(ge=0, description="Tükendi olan sayfa")]
    errors: Annotated[int, Field(ge=0, description="Okunamayan sayfa")]


class JobResponse(APIModel):
    id: UUID
    job_type: Literal["onboard_product", "refresh_product"]
    status: JobStatus
    stage: str = Field(
        min_length=1,
        description=(
            "Adım: queued, waiting_schedule, waiting_lock, retrying, interrupted "
            "(kuyrukta); starting, discovering, saving, collecting (çalışırken); "
            "bitince durumla aynı"
        ),
    )
    progress_pct: Annotated[int, Field(ge=0, le=100)]
    attempt: Annotated[int, Field(ge=0)]
    max_attempts: Annotated[int, Field(ge=1)]
    cancel_requested: bool = Field(
        description="Çalışan işten durması istendi; iş güvenli bir noktada durur"
    )
    target: OnboardingTarget | None = Field(
        description="Telefon ekleme işinin hedefi; diğer işlerde null"
    )
    result: JobResultResponse | None = Field(description="Yalnız başarılı işte dolu")
    error: JobErrorResponse | None = Field(
        description="Son hatanın nedeni; iş yeniden denenecekse de doludur"
    )
    created_at: UTCDateTime
    started_at: UTCDateTime | None
    completed_at: UTCDateTime | None


class JobsResponse(APIModel):
    items: tuple[JobResponse, ...] = Field(description="En yeni önce")


class OnboardingAcceptedResponse(APIModel):
    job: JobResponse
    created: bool = Field(
        description="false: aynı telefonun bekleyen veya çalışan işi döndü"
    )
