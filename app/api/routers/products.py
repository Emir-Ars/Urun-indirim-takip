"""Ürün listesi, katalog özeti, karşılaştırma, ürün detayı ve alt kaynakları."""

from typing import Annotated

from fastapi import APIRouter, Query, Request
from starlette.responses import JSONResponse

from app.api.models import (
    SummaryQuery,
    brands_response,
    compare_response,
    overview_response,
    platforms_response,
    product_cimri_history_response,
    product_history_response,
    product_offers_response,
    product_response,
    product_statistics_response,
    products_summary_response,
)
from app.api.routers.deps import (
    BrandFilter,
    CompareKeys,
    Days,
    PageLimit,
    PageOffset,
    PriceFilter,
    ProductKey,
    SearchText,
    SortOrder,
    StateFilter,
    StorageFilter,
    PlatformFilter,
    _request_id,
    error_response,
    invalid_request,
    parse_compare_keys,
    product_not_found,
    ready_connection,
    request_time,
)
from app.api.schemas import (
    BrandsResponse,
    CompareResponse,
    OverviewResponse,
    PlatformsResponse,
    ProductCimriHistoryResponse,
    ProductHistoryResponse,
    ProductOffersResponse,
    ProductResponse,
    ProductStatisticsResponse,
    ProductSummaryResponse,
)
from app.contracts import Product
from app.database import read

TAG = "Ürünler"

router = APIRouter(tags=[TAG])

OfferPlatform = Annotated[
    str | None,
    Query(
        pattern=r"^[a-z][a-z0-9_]*$",
        max_length=32,
        description=(
            "Yalnız bu platformun sayfaları (ör. trendyol, hepsiburada); "
            "verilmezse her platform ayrı küme olarak değerlendirilir"
        ),
    ),
]
IncludeOutliers = Annotated[
    bool,
    Query(
        description=(
            "false ise aykırı işaretli teklifler listeden çıkarılır; "
            "outlier_count yine tespit edilen sayıyı verir"
        )
    ),
]


@router.get(
    "/api/v1/products",
    response_model=tuple[Product, ...],
    summary="Etkin telefon listesi",
    description="Katalogdaki etkin telefonları kimlik sırasıyla döndürür.",
)
def products(request: Request) -> tuple[Product, ...]:
    with ready_connection(request) as conn:
        return read.list_products(conn)


@router.get(
    "/api/v1/products/summary",
    response_model=ProductSummaryResponse,
    summary="Katalog fiyat ve durum özeti",
    description=(
        "Tüm etkin telefonların güncel fiyat, karşılaştırılabilir değişim, "
        "30 günlük tam kapsamlı dip ve durum özetini tek sorguda döndürür. "
        "İsteğe bağlı arama, filtre, sıralama ve sayfalama uygulanabilir; "
        "parametresiz istek bütün etkin ürünleri katalog sırasıyla verir."
    ),
)
def products_summary(
    request: Request,
    q: SearchText = None,
    brand: BrandFilter = None,
    storage_gb: StorageFilter = None,
    state: StateFilter = None,
    platform: PlatformFilter = None,
    min_price: PriceFilter = None,
    max_price: PriceFilter = None,
    sort: SortOrder = None,
    limit: PageLimit = None,
    offset: PageOffset = 0,
) -> ProductSummaryResponse | JSONResponse:
    if min_price is not None and max_price is not None and min_price > max_price:
        return invalid_request(request)
    query = SummaryQuery(
        q=q,
        brand=brand,
        storage_gb=storage_gb,
        state=state,
        platform=platform,
        min_price=min_price,
        max_price=max_price,
        sort=sort,
        limit=limit,
        offset=offset,
    )
    with ready_connection(request) as conn:
        rows = read.read_products_summary(conn)
    return products_summary_response(rows, request_time(request), query)


@router.get(
    "/api/v1/overview",
    response_model=OverviewResponse,
    summary="Ana sayfa özeti: durumlar, markalar, fırsatlar ve son tur",
    description=(
        "Durum sayıları, marka dağılımı, platform fiyat liderliği, "
        "karşılaştırılabilir en çok düşen 5 ürün, 30 günlük dibe en yakın "
        "5 ürün ve son toplama turunu tek salt okunur işlemde döndürür."
    ),
)
def overview(request: Request) -> OverviewResponse:
    with ready_connection(request) as conn:
        snapshot = read.read_overview(conn)
    return overview_response(snapshot, request_time(request))


@router.get(
    "/api/v1/compare",
    response_model=CompareResponse,
    summary="2–4 telefonun aynı veri anından karşılaştırması",
    description=(
        "İstenen sırayla her telefonun ürün detayı cevabını döndürür; "
        "bütün ürünler tek salt okunur işlemde okunur. Bilinmeyen ürün 404."
    ),
)
def compare(
    request: Request,
    keys: CompareKeys,
    history_days: Days = 30,
    cimri_days: Days = 90,
) -> CompareResponse | JSONResponse:
    product_keys = parse_compare_keys(keys)
    if product_keys is None:
        return invalid_request(request)
    with ready_connection(request) as conn:
        snapshots = read.read_products(conn, product_keys, history_days, cimri_days)
    missing = next(
        (key for key, item in zip(product_keys, snapshots) if item is None), None
    )
    if missing is not None:
        return error_response(
            404,
            "product_not_found",
            f"Telefon bulunamadı: {missing}",
            request_id=_request_id(request),
        )
    return compare_response(snapshots, request_time(request))


@router.get(
    "/api/v1/brands",
    response_model=BrandsResponse,
    summary="Marka kırılımı: ürün, teklif, fiyat aralığı ve kapasiteler",
    description=(
        "Etkin telefonları markaya göre toplar: ürün ve güncel teklif sayısı, "
        "en ucuz fiyatların en düşüğü/en yükseği ve depolama kapasiteleri. "
        "Katalog özetiyle aynı tek salt okunur sorgudan hesaplanır."
    ),
)
def brands(request: Request) -> BrandsResponse:
    with ready_connection(request) as conn:
        rows = read.read_products_summary(conn)
    return brands_response(rows, request_time(request))


@router.get(
    "/api/v1/platforms",
    response_model=PlatformsResponse,
    summary="Platform kırılımı: fiyat liderliği ve teklif veren ürünler",
    description=(
        "Her kayıtlı platform için en ucuz teklifin o platformda olduğu ürün "
        "sayısını ve son turunda o platformda fiyatlı teklifi olan ürün "
        "sayısını tek salt okunur işlemde döndürür."
    ),
)
def platforms(request: Request) -> PlatformsResponse:
    with ready_connection(request) as conn:
        data = read.read_platform_breakdown(conn)
    return platforms_response(data, request_time(request))


@router.get(
    "/api/v1/products/{product_key}",
    response_model=ProductResponse,
    summary="Tek telefon detayı, istatistikler ve geçmiş",
    description=(
        "Seçili telefonun son tur sonuçlarını, kendi fiyat geçmişini, "
        "ayrı Cimri geçmişini ve fiyat istatistiklerini döndürür."
    ),
)
def product(
    request: Request,
    product_key: ProductKey,
    history_days: Days = 30,
    cimri_days: Days = 366,
) -> ProductResponse | JSONResponse:
    with ready_connection(request) as conn:
        snapshot = read.read_product(conn, product_key, history_days, cimri_days)
    if snapshot is None:
        return product_not_found(request)
    return product_response(snapshot, request_time(request))


@router.get(
    "/api/v1/products/{product_key}/offers",
    response_model=ProductOffersResponse,
    summary="Son turun teklifleri ve aykırı fiyat işaretleri",
    description=(
        "Seçili telefonun son turdaki bütün sayfalarını döndürür. Fiyatlı "
        "teklifler her platformda ayrı değerlendirilir: 5+ teklifte Hampel/MAD, "
        "2–4 teklifte oran kuralıyla aşağı yönlü aykırı fiyatlar işaretlenir; "
        "hiçbir teklif silinmez."
    ),
)
def product_offers(
    request: Request,
    product_key: ProductKey,
    platform: OfferPlatform = None,
    include_outliers: IncludeOutliers = True,
) -> ProductOffersResponse | JSONResponse:
    with ready_connection(request) as conn:
        snapshot = read.read_product(conn, product_key, 30, 1)
    if snapshot is None:
        return product_not_found(request)
    return product_offers_response(
        snapshot,
        request_time(request),
        platform=platform,
        include_outliers=include_outliers,
    )


@router.get(
    "/api/v1/products/{product_key}/history",
    response_model=ProductHistoryResponse,
    summary="Kendi fiyat geçmişi (tur bazında)",
    description=(
        "Seçili telefonun son turundan geriye `days` gün içindeki tur bazlı "
        "en ucuz fiyat geçmişini döndürür."
    ),
)
def product_history(
    request: Request,
    product_key: ProductKey,
    days: Days = 30,
) -> ProductHistoryResponse | JSONResponse:
    with ready_connection(request) as conn:
        snapshot = read.read_product(conn, product_key, days, 1)
    if snapshot is None:
        return product_not_found(request)
    return product_history_response(snapshot, days, request_time(request))


@router.get(
    "/api/v1/products/{product_key}/cimri-history",
    response_model=ProductCimriHistoryResponse,
    summary="Cimri günlük fiyat geçmişi",
    description=(
        "Seçili telefonun son Cimri gününden geriye `days` gün içindeki ayrı "
        "Cimri fiyat geçmişini döndürür; kendi toplanan fiyatlarla karışmaz."
    ),
)
def product_cimri_history(
    request: Request,
    product_key: ProductKey,
    days: Days = 366,
) -> ProductCimriHistoryResponse | JSONResponse:
    with ready_connection(request) as conn:
        snapshot = read.read_product(conn, product_key, 1, days)
    if snapshot is None:
        return product_not_found(request)
    return product_cimri_history_response(snapshot, days, request_time(request))


@router.get(
    "/api/v1/products/{product_key}/statistics",
    response_model=ProductStatisticsResponse,
    summary="Fiyat istatistikleri, platform bazlı 10 günlük dip ve kıtlık oranı",
    description=(
        "30 günlük istatistikleri, ürünün son tamamlanmış turundan geriye "
        "10 gün içindeki tamamlanmış turlarda platform bazlı en düşük fiyatı "
        "ve son turun stok/kıtlık özetini aynı veri anından döndürür."
    ),
)
def product_statistics(
    request: Request,
    product_key: ProductKey,
) -> ProductStatisticsResponse | JSONResponse:
    generated_at = request_time(request)
    with ready_connection(request) as conn:
        # 10 günlük pencere istek anına değil son tamamlanmış tura sabitlenir;
        # eski veri paketlerinde (ör. Docker teslim kopyası) pencere boş kalmaz.
        data = read.read_product_statistics(conn, product_key)
    if data is None:
        return product_not_found(request)
    return product_statistics_response(data, generated_at)
