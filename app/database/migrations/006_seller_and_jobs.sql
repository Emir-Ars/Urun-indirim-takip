-- 006: Satıcı portföyü, asenkron iş kuyruğu, idempotency, öneri geçmişi ve uyarılar.
-- Para TRY kuruş (integer), oran numeric(5,4), zaman timestamptz (UTC + isfinite).
-- CHECK ifadeleri NULL sonuç verirse satır kabul edilir; nullable alanlar IS NULL ile korunur.
-- Faz 4'e ait model_predictions tablosu bu migration kapsamı dışındadır.

-- Satıcının takip ettiği ürünler ve kişisel maliyet/tarife varsayılanları.
CREATE TABLE seller_listings (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    seller_id bigint NOT NULL DEFAULT 1 CHECK (seller_id > 0),
    product_id integer NOT NULL REFERENCES products (product_id),
    platform text REFERENCES platforms (key),
    target_price_kurus integer NOT NULL CHECK (target_price_kurus > 0),
    cost_inc_vat_kurus integer
        CHECK (cost_inc_vat_kurus IS NULL OR cost_inc_vat_kurus > 0),
    commission_rate_override numeric(5, 4) CHECK (
        commission_rate_override IS NULL
        OR (commission_rate_override >= 0 AND commission_rate_override <= 0.5000)
    ),
    commission_includes_vat boolean NOT NULL DEFAULT true,
    shipping_inc_vat_kurus integer NOT NULL DEFAULT 9834
        CHECK (shipping_inc_vat_kurus >= 0 AND shipping_inc_vat_kurus <= 10000000),
    service_fee_inc_vat_kurus integer NOT NULL DEFAULT 1319
        CHECK (service_fee_inc_vat_kurus >= 0 AND service_fee_inc_vat_kurus <= 10000000),
    is_same_day_ship boolean NOT NULL DEFAULT false,
    return_risk_rate numeric(5, 4) NOT NULL DEFAULT 0.0000
        CHECK (return_risk_rate >= 0 AND return_risk_rate <= 0.3000),
    min_net_margin numeric(5, 4) NOT NULL DEFAULT 0.0000
        CHECK (min_net_margin >= 0 AND min_net_margin <= 0.5000),
    strategy_mode text NOT NULL DEFAULT 'balanced'
        CHECK (strategy_mode IN ('fast', 'balanced', 'margin')),
    is_refurbished boolean NOT NULL DEFAULT false,
    version integer NOT NULL DEFAULT 1 CHECK (version > 0),
    deleted_at timestamptz CHECK (deleted_at IS NULL OR isfinite(deleted_at)),
    created_at timestamptz NOT NULL DEFAULT now() CHECK (isfinite(created_at)),
    updated_at timestamptz NOT NULL DEFAULT now() CHECK (isfinite(updated_at)),
    CHECK (updated_at >= created_at),
    CHECK (deleted_at IS NULL OR deleted_at >= created_at)
);
-- Soft delete edilen ürün aynı satıcı için yeniden eklenebilsin; aktifte tekil kalsın.
CREATE UNIQUE INDEX uq_seller_listings_active_product
    ON seller_listings (seller_id, product_id) WHERE deleted_at IS NULL;
CREATE INDEX idx_seller_listings_seller_active
    ON seller_listings (seller_id, updated_at DESC) WHERE deleted_at IS NULL;

-- PostgreSQL tabanlı asenkron keşif ve fiyat yenileme iş kuyruğu.
CREATE TABLE scrape_jobs (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    seller_id bigint NOT NULL DEFAULT 1 CHECK (seller_id > 0),
    job_type text NOT NULL CHECK (job_type IN ('onboard_product', 'refresh_product')),
    dedupe_key text NOT NULL CHECK (dedupe_key <> ''),
    payload jsonb NOT NULL CHECK (jsonb_typeof(payload) = 'object'),
    status text NOT NULL DEFAULT 'queued'
        CHECK (status IN ('queued', 'running', 'succeeded', 'failed', 'cancelled')),
    priority smallint NOT NULL DEFAULT 0,
    stage text NOT NULL DEFAULT 'queued' CHECK (stage <> ''),
    progress_pct smallint NOT NULL DEFAULT 0 CHECK (progress_pct BETWEEN 0 AND 100),
    attempt integer NOT NULL DEFAULT 0 CHECK (attempt >= 0),
    max_attempts integer NOT NULL DEFAULT 3 CHECK (max_attempts BETWEEN 1 AND 10),
    run_after timestamptz NOT NULL DEFAULT now() CHECK (isfinite(run_after)),
    worker_id text CHECK (worker_id IS NULL OR worker_id <> ''),
    heartbeat_at timestamptz CHECK (heartbeat_at IS NULL OR isfinite(heartbeat_at)),
    lease_expires_at timestamptz
        CHECK (lease_expires_at IS NULL OR isfinite(lease_expires_at)),
    cancel_requested_at timestamptz
        CHECK (cancel_requested_at IS NULL OR isfinite(cancel_requested_at)),
    result jsonb CHECK (result IS NULL OR jsonb_typeof(result) = 'object'),
    problem_detail jsonb
        CHECK (problem_detail IS NULL OR jsonb_typeof(problem_detail) = 'object'),
    created_at timestamptz NOT NULL DEFAULT now() CHECK (isfinite(created_at)),
    started_at timestamptz CHECK (started_at IS NULL OR isfinite(started_at)),
    completed_at timestamptz CHECK (completed_at IS NULL OR isfinite(completed_at)),
    CHECK (attempt <= max_attempts),
    CHECK ((status IN ('succeeded', 'failed', 'cancelled')) = (completed_at IS NOT NULL)),
    CHECK (
        status <> 'running'
        OR (
            worker_id IS NOT NULL
            AND started_at IS NOT NULL
            AND lease_expires_at IS NOT NULL
        )
    ),
    CHECK (started_at IS NULL OR started_at >= created_at),
    CHECK (completed_at IS NULL OR completed_at >= created_at)
);
-- Aynı hedef için eşzamanlı iki aktif iş açılmasını veritabanı düzeyinde engeller.
CREATE UNIQUE INDEX uq_scrape_jobs_active_dedupe
    ON scrape_jobs (dedupe_key) WHERE status IN ('queued', 'running');
CREATE INDEX idx_scrape_jobs_poll
    ON scrape_jobs (priority DESC, run_after, created_at) WHERE status = 'queued';
CREATE INDEX idx_scrape_jobs_lease
    ON scrape_jobs (lease_expires_at) WHERE status = 'running';
CREATE INDEX idx_scrape_jobs_seller_created
    ON scrape_jobs (seller_id, created_at DESC);
-- Heartbeat/progress güncellemeleri sık olduğundan tablo şişmesini sınırlar.
ALTER TABLE scrape_jobs
    SET (autovacuum_vacuum_scale_factor = 0.01, autovacuum_vacuum_threshold = 50);

-- Yeniden denenen POST isteklerinin çift iş/kayıt üretmesini önleyen üç durumlu anahtar.
CREATE TABLE idempotency_keys (
    seller_id bigint NOT NULL DEFAULT 1 CHECK (seller_id > 0),
    idempotency_key text NOT NULL
        CHECK (idempotency_key <> '' AND char_length(idempotency_key) <= 128),
    request_hash text NOT NULL CHECK (request_hash ~ '^[0-9a-f]{64}$'),
    state text NOT NULL CHECK (state IN ('in_flight', 'completed', 'failed')),
    status_code integer CHECK (status_code IS NULL OR status_code BETWEEN 100 AND 599),
    response_body jsonb,
    job_id uuid REFERENCES scrape_jobs (id),
    expires_at timestamptz NOT NULL DEFAULT (now() + interval '24 hours')
        CHECK (isfinite(expires_at)),
    created_at timestamptz NOT NULL DEFAULT now() CHECK (isfinite(created_at)),
    PRIMARY KEY (seller_id, idempotency_key),
    CHECK (expires_at > created_at),
    CHECK (
        (state = 'in_flight' AND status_code IS NULL)
        OR (state IN ('completed', 'failed') AND status_code IS NOT NULL)
    )
);
CREATE INDEX idx_idempotency_keys_expires_at
    ON idempotency_keys (expires_at);

-- Üretilen fiyat önerisi ve satıcı geri bildirimi.
CREATE TABLE price_recommendations (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    listing_id bigint NOT NULL REFERENCES seller_listings (id),
    computed_at timestamptz NOT NULL DEFAULT now() CHECK (isfinite(computed_at)),
    p_floor_econ_kurus integer
        CHECK (p_floor_econ_kurus IS NULL OR p_floor_econ_kurus > 0),
    p_floor_cash_kurus integer
        CHECK (p_floor_cash_kurus IS NULL OR p_floor_cash_kurus > 0),
    p_fast_kurus integer NOT NULL CHECK (p_fast_kurus > 0),
    p_balanced_kurus integer NOT NULL CHECK (p_balanced_kurus > 0),
    p_margin_kurus integer NOT NULL CHECK (p_margin_kurus > 0),
    confidence_score smallint NOT NULL CHECK (confidence_score BETWEEN 0 AND 100),
    breakdown_json jsonb NOT NULL CHECK (jsonb_typeof(breakdown_json) = 'object'),
    seller_feedback text CHECK (
        seller_feedback IS NULL
        OR seller_feedback IN ('applied', 'too_low', 'too_high', 'ignored')
    ),
    CHECK (p_fast_kurus <= p_balanced_kurus AND p_balanced_kurus <= p_margin_kurus)
);
CREATE INDEX idx_price_recommendations_listing_time
    ON price_recommendations (listing_id, computed_at DESC);

-- Satıcıya gösterilen risk/fırsat uyarıları ve kapatma durumu.
CREATE TABLE seller_alerts (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    seller_id bigint NOT NULL DEFAULT 1 CHECK (seller_id > 0),
    listing_id bigint REFERENCES seller_listings (id),
    alert_type text NOT NULL CHECK (alert_type <> ''),
    severity text NOT NULL CHECK (severity IN ('info', 'warning', 'critical')),
    payload jsonb NOT NULL CHECK (jsonb_typeof(payload) = 'object'),
    status text NOT NULL DEFAULT 'open'
        CHECK (status IN ('open', 'dismissed', 'resolved')),
    created_at timestamptz NOT NULL DEFAULT now() CHECK (isfinite(created_at)),
    resolved_at timestamptz CHECK (resolved_at IS NULL OR isfinite(resolved_at)),
    CHECK ((status = 'open') = (resolved_at IS NULL)),
    CHECK (resolved_at IS NULL OR resolved_at >= created_at)
);
CREATE INDEX idx_seller_alerts_seller_status
    ON seller_alerts (seller_id, status, created_at DESC);
