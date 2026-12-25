"""Telefon ekleme ve fiyat yenileme işlerinin adımları.

Worker siteye kendisi gitmez: mevcut `app.discovery` ve `app.collection`
komutlarını alt süreçte çalıştırır. Tarama kilidini, istek aralığını ve kimlik
kurallarını o komutlar uygular.

Her adım katalogdaki duruma bakarak başlar; yarıda kalan iş yeniden
çalıştırıldığında yapılmış adımı tekrarlamaz.
"""

from collections.abc import Callable
from contextlib import contextmanager
from datetime import datetime, timedelta
import os
from pathlib import Path
import re
import sys
import tempfile
from time import monotonic

import psycopg
from pydantic import Field, ValidationError

from app.api.portfolio_schemas import OnboardingTarget
from app.contracts import Catalog, Contract, DiscoveryReport, Key, Product
from app.database.catalog_sync import read_catalog
from app.discovery.acceptance import decide
from app.discovery.targets import (
    TargetConflict,
    add_target,
    allow_storage,
    plan_target,
    same_phone,
    widen_target,
    write_trial_config,
)
from app.scrape_lock import ScrapeBusy, scrape_lock
from app.scraper.parsing import excluded_term
from app.settings import Settings
from app.worker import queue, schedule
from app.worker.process import run_command

HEARTBEAT_SECONDS = 5
# Tek hedefin keşfi ~1,5 dk sürer; istek bütçesi (platform başına 200) dolarsa uzar.
DISCOVERY_TIMEOUT = timedelta(minutes=12)
COLLECTION_TIMEOUT = timedelta(minutes=8)
SAVE_TIMEOUT = timedelta(minutes=1)
LOCK_RETRY = timedelta(minutes=2)
BUSY_EXIT = 3
LOG_TAIL_BYTES = 4096
SAVE_FAILED = "Bulunan telefon kataloğa yazılamadı."
_PROGRESS = re.compile(r"^\[(keşif )?(\d+)/(\d+)\].*$", re.MULTILINE)


class CancelRequested(Exception):
    """Satıcı işi iptal etti."""


class Postponed(Exception):
    """İşin kendi hatası değil; deneme hakkı harcanmadan sonra sürdürülür."""

    def __init__(self, stage: str, delay: timedelta):
        super().__init__(stage)
        self.stage = stage
        self.delay = delay


class JobFailed(Exception):
    """Mesaj satıcıya gösterilir; `retry` ise deneme hakkı kaldıkça yinelenir."""

    def __init__(self, code: str, message: str, *, retry: bool = False):
        super().__init__(message)
        self.code = code
        self.retry = retry

    @property
    def problem(self) -> dict:
        return {"code": self.code, "message": str(self)}


class RefreshTarget(Contract):
    product_key: Key = Field(max_length=128)


class JobRun:
    """Tek işin çalışması: komutları başlatır, kirayı uzatır, iptali izler."""

    def __init__(
        self,
        conn: psycopg.Connection,
        worker_id: str,
        job: queue.Job,
        settings: Settings,
        *,
        clock: Callable[[], datetime] = datetime.now,
        watch: Callable[[], None] = lambda: None,
    ):
        self.conn = conn
        self.worker_id = worker_id
        self.job = job
        self.settings = settings
        self.clock = clock
        self.watch = watch

    def run(self) -> dict:
        """İşi yapar ve sonucunu döndürür; bitemezse yukarıdaki hatalardan biri."""
        model, action = {
            "onboard_product": (OnboardingTarget, self.onboard),
            "refresh_product": (RefreshTarget, self.refresh),
        }[self.job.job_type]
        try:
            payload = model.model_validate(self.job.payload)
        except ValidationError as exc:
            raise JobFailed("invalid_payload", "İşin bilgileri geçersiz.") from exc
        return action(payload)

    # --- Adımlar -----------------------------------------------------------------

    def onboard(self, wanted: OnboardingTarget) -> dict:
        catalog = self.catalog()
        try:
            target, is_new = plan_target(
                self.settings.discovery(),
                brand=wanted.brand,
                model=wanted.model,
                network=wanted.network,
                exclude_terms=wanted.exclude_terms,
                storages_gb=[wanted.storage_gb],
                products=catalog.products,
            )
        except TargetConflict as exc:
            raise JobFailed(exc.code, str(exc)) from exc
        product = _find_product(catalog, target, wanted.storage_gb)
        # Kapatılmış telefon aranmaz: arama ona sayfa ekleyemez ama ayarı
        # değiştirebilirdi. Nedenini collect söyler.
        if product is None or (product.active and not _has_page(catalog, product)):
            self.discover(target, is_new, product, wanted.storage_gb)
            catalog = self.catalog()
            product = _find_product(catalog, target, wanted.storage_gb)
            if product is None:
                raise JobFailed("discovery_failed", SAVE_FAILED, retry=True)
        return self.collect(catalog, product)

    def refresh(self, wanted: RefreshTarget) -> dict:
        catalog = self.catalog()
        for product in catalog.products:
            if product.product_key == wanted.product_key:
                return self.collect(catalog, product)
        raise JobFailed("product_not_found", "Telefon katalogda bulunamadı.")

    def discover(self, target, is_new: bool, product, storage_gb: int) -> None:
        """Telefonu arar; istenen kapasite kesin bulunduysa kataloğa yazar.

        Arama önizlemedir ve hiçbir şey yazmaz. Sonuç denetlendikten sonra aynı
        rapor uygulanır; hedef ya da genişleyen depolama sınırı da ancak o zaman
        kalıcı olur. Böylece bulunamayan ya da belirsiz bir ad katalogda ve
        ayarlarda iz bırakmaz.
        """
        widened = allow_storage(target, storage_gb)
        stamp = f"{self.clock():%Y-%m-%d_%H-%M-%S}_{str(self.job.id)[:8]}"
        report_path = self.settings.discovery_report_dir / f"is_{stamp}.json"
        with tempfile.TemporaryDirectory(prefix="fiyat_takip_is_") as folder:
            env = {}
            if is_new or widened != target:
                trial = Path(folder) / "discovery.json"
                write_trial_config(self.settings.discovery_path, trial, widened)
                env["DISCOVERY_PATH"] = str(trial)
            code = self.command(
                [
                    "app.discovery",
                    "--dry-run",
                    f"--target={target.key}",
                    f"--report={report_path}",
                ],
                "discovering",
                (5, 65),
                DISCOVERY_TIMEOUT,
                env=env,
            )
            if code not in (0, 2):
                raise JobFailed(
                    "discovery_failed", "Telefon araması tamamlanamadı.", retry=True
                )
            report = _read_report(report_path)
            if product is None:
                if f"{target.key}_{storage_gb}gb" not in report.added_products:
                    raise _not_found(report, storage_gb)
            elif not report.added_listings or (
                widened.storages_gb and storage_gb not in _found_storages(report)
            ):
                # Ürün katalogda ama istenen depolamanın yeni sayfası yok. Sınırlı
                # hedefte başka depolamanın sayfası için de kayıt yapılmaz.
                return
            if is_new and target.network is None:
                target = _with_network_rule(report, target)
            # Katalog ve ayar aynı kilit altında yazılır; araya tur giremez.
            with self.writing_lock():
                # Önce hedef: iş burada kesilirse sonraki deneme aynı ağ kuralıyla
                # sürer. Komut deneme ayarını okuduğu için bundan etkilenmez.
                if is_new:
                    add_target(self.settings.discovery_path, target)
                elif widened != target:
                    try:
                        widen_target(self.settings.discovery_path, target, storage_gb)
                    except TargetConflict as exc:
                        raise JobFailed(
                            "discovery_failed", SAVE_FAILED, retry=True
                        ) from exc
                code = self.command(
                    ["app.discovery", f"--apply-report={report_path}"],
                    "saving",
                    (65, 75),
                    SAVE_TIMEOUT,
                    env=env,
                    cancellable=False,
                )
                if code not in (0, 2):
                    raise JobFailed("discovery_failed", SAVE_FAILED, retry=True)

    def collect(self, catalog: Catalog, product: Product) -> dict:
        if not product.active:
            raise JobFailed("product_inactive", "Telefon katalogda kapatılmış.")
        if not _has_page(catalog, product):
            raise JobFailed(
                "no_active_page", "Telefonun katalogda açık satış sayfası yok."
            )
        before = queue.last_run_id(self.conn)
        # Telefon artık katalogda ve okuma kısa sürer; yarıda kesmek turu açık
        # bırakabileceği için iptal burada işlenmez.
        code = self.command(
            ["app.collection", f"--prefix={product.product_key}"],
            "collecting",
            (75, 99),
            COLLECTION_TIMEOUT,
            cancellable=False,
        )
        outcome = queue.run_outcomes(self.conn, product.product_key, before)
        if code not in (0, 2) or outcome is None:
            raise JobFailed(
                "collection_failed", "Fiyatlar okunurken hata oluştu.", retry=True
            )
        run_id, counts = outcome
        result = {
            "product_key": product.product_key,
            "run_id": run_id,
            "offers": counts.get("offer", 0),
            "sold_out": counts.get("sold_out", 0),
            "errors": counts.get("error", 0),
        }
        if not result["offers"] and not result["sold_out"]:
            raise JobFailed(
                "prices_unreadable",
                "Telefon katalogda ama fiyat sayfaları şu anda okunamadı; "
                "sonraki turda yeniden denenecek.",
                retry=True,
            )
        return result

    # --- Yardımcılar ---------------------------------------------------------------

    @contextmanager
    def writing_lock(self):
        try:
            with scrape_lock(self.settings.lock_path):
                yield
        except ScrapeBusy as exc:
            raise Postponed(queue.WAITING_LOCK, LOCK_RETRY) from exc

    def catalog(self) -> Catalog:
        return read_catalog(self.settings.catalog_path)[0]

    def command(
        self,
        args: list[str],
        stage: str,
        span: tuple[int, int],
        timeout: timedelta,
        *,
        env: dict | None = None,
        cancellable: bool = True,
    ) -> int:
        """Komutu çalıştırır; kilit doluysa ya da tur yaklaşırsa işi erteler."""
        now = self.clock()
        quiet = schedule.quiet_until(now, timeout + schedule.STOP_BEFORE)
        if quiet is not None:
            raise Postponed(queue.WAITING_SCHEDULE, quiet - now)
        tour_limit = schedule.next_start(now) - schedule.STOP_BEFORE
        timeout_limit = now + timeout
        log_path = self.settings.log_dir / (
            f"is_{now:%Y-%m-%d_%H-%M-%S}_{str(self.job.id)[:8]}_{stage}.log"
        )
        next_beat = 0.0

        def tick():
            nonlocal next_beat
            self.watch()
            now = self.clock()
            if now >= tour_limit:
                resume = tour_limit + schedule.STOP_BEFORE + schedule.QUIET_AFTER
                raise Postponed(queue.WAITING_SCHEDULE, resume - now)
            if now >= timeout_limit:
                raise JobFailed("timeout", "İşlem çok uzun sürdü.", retry=True)
            if monotonic() < next_beat:
                return
            next_beat = monotonic() + HEARTBEAT_SECONDS
            low, high = span
            progress = low + int((high - low) * log_progress(log_path))
            if (
                queue.heartbeat(self.conn, self.job.id, self.worker_id, stage, progress)
                and cancellable
            ):
                raise CancelRequested(self.job.id)

        tick()
        code = run_command(
            [sys.executable, "-m", *args], log_path=log_path, env=env, tick=tick
        )
        if code == BUSY_EXIT:
            raise Postponed(queue.WAITING_LOCK, LOCK_RETRY)
        return code


def log_progress(path: Path) -> float:
    """Komutun `[3/8]` satırlarından ilerleme oranı; satır yoksa 0."""
    try:
        with path.open("rb") as log:
            log.seek(0, os.SEEK_END)
            log.seek(max(0, log.tell() - LOG_TAIL_BYTES))
            text = log.read().decode("utf-8", errors="replace")
    except FileNotFoundError:
        return 0.0
    lines = list(_PROGRESS.finditer(text))
    if not lines:
        return 0.0
    step, total = int(lines[-1][2]), int(lines[-1][3])
    # Keşif her adımı başlarken de yazar; başlayan adım bitmiş sayılmaz.
    if lines[-1][1] and lines[-1][0].rstrip().endswith("başladı"):
        step -= 1
    return min(step / total, 1.0) if total else 0.0


def _find_product(catalog: Catalog, target, storage_gb: int) -> Product | None:
    for product in catalog.products:
        if product.storage_gb == storage_gb and same_phone(
            product, target.brand, target.model
        ):
            return product
    return None


def _has_page(catalog: Catalog, product: Product) -> bool:
    platforms = {platform.key for platform in catalog.platforms if platform.active}
    return any(
        item.active
        and item.product_id == product.product_id
        and item.platform in platforms
        for item in catalog.listings
    )


def _read_report(path: Path) -> DiscoveryReport:
    try:
        return DiscoveryReport.model_validate_json(path.read_text(encoding="utf-8"))
    except (OSError, ValidationError) as exc:
        raise JobFailed(
            "discovery_failed", "Arama raporu okunamadı.", retry=True
        ) from exc


def _with_network_rule(report: DiscoveryReport, target):
    """Aynı adlı 4G ve 5G telefonların tek ürüne karışmasını önler.

    5G kanıtı yalnız başlıktır: satıcılar "Mobil Bağlantı Hızı" alanını sık
    yanlış doldurur (S25 Ultra sayfalarının çoğu "4.5G" yazar).
    """
    pages = [
        item.evidence
        for result in report.results
        for item in result.decisions
        if item.status == "verified"
    ]
    titled_5g = [
        excluded_term([f.value for f in page.facts if f.field == "name"], ["5G"])
        for page in pages
    ]
    as_4g = target.model_copy(update={"network": "4G"})
    only_4g = [decide(page, as_4g).status == "verified" for page in pages]
    if any(titled_5g) and any(only_4g):
        raise JobFailed(
            "network_required",
            "Bu adla hem 4G hem 5G telefon bulundu; ağını seçerek yeniden ekleyin.",
        )
    # Bütün sayfalar aynı şeyi söylüyorsa haftalık keşif sonradan diğerini eklemesin.
    if pages and all(titled_5g):
        return target.model_copy(update={"network": "5G"})
    if pages and all(only_4g):
        terms = [*target.exclude_terms, "5G"]
        return target.model_copy(update={"exclude_terms": list(dict.fromkeys(terms))})
    return target


def _found_storages(report: DiscoveryReport) -> list[int]:
    return sorted(
        {item.storage_gb for result in report.results for item in result.candidates}
    )


def _not_found(report: DiscoveryReport, storage_gb: int) -> JobFailed:
    """Biten ama telefonu bulamayan aramanın nedenini rapordan çıkarır."""
    if any(issue.reason == "search_fetch" for issue in report.pending):
        return JobFailed(
            "marketplace_unreachable",
            "Pazaryeri araması yanıt vermedi; telefon bulunamadı.",
            retry=True,
        )
    if any(issue.reason == "catalog_conflict" for issue in report.rejected):
        return JobFailed(
            "catalog_conflict",
            "Bulunan sayfalar katalogda başka bir telefona kayıtlı.",
        )
    found = _found_storages(report)
    if found:
        sizes = ", ".join(f"{size} GB" for size in found)
        return JobFailed(
            "capacity_not_found",
            f"Telefonun {storage_gb} GB sürümü bulunamadı; bulunan: {sizes}.",
        )
    return JobFailed(
        "phone_not_found",
        "Bu ada tam uyan satış sayfası bulunamadı; marka ve modeli denetleyin.",
    )
