// Bu dosya web/openapi.json üzerinden otomatik üretilir; elle düzenlemeyin.
// Güncellemek için web/ klasöründe: npm run api:types

export interface paths {
    "/livez": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Süreç canlılığı (liveness)
         * @description Veritabanına gitmeden API sürecinin ayakta olduğunu doğrular.
         */
        get: operations["livez_livez_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/health": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Veritabanı ve şema hazırlığı (readiness)
         * @description Salt okunur rol, 8 zorunlu nesne ve migration durumunu denetler.
         */
        get: operations["health_health_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/delivery": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Docker teslim kopyası bilgisi
         * @description Veritabanına gitmeden, ayarlanmışsa teslim kaydını okur: veri aktarım ve hazırlama zamanı, kod commit'i ve kısa paket özeti. Normal kurulumda mode=local; kayıt okunamazsa verified=false döner.
         */
        get: operations["delivery_api_v1_delivery_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/metrics": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * API istek ölçümleri
         * @description Veritabanına gitmeden, bu API süreci açıldığından beri istek sayısı, durum sınıfları, 304 oranı ve uç şablonu bazında son istekler için ortalama/p95 süre (ms). Bellekte tutulur; süreç yeniden başlayınca sıfırlanır. IP, sorgu parametresi veya ürün anahtarı tutulmaz; bu ucun kendi istekleri sayılmaz.
         */
        get: operations["metrics_api_v1_metrics_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/status": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Küresel tur durumu
         * @description Çalışan ve son tamamlanan küresel toplama turunu döndürür.
         */
        get: operations["status_api_v1_status_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/products": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Etkin telefon listesi
         * @description Katalogdaki etkin telefonları kimlik sırasıyla döndürür.
         */
        get: operations["products_api_v1_products_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/products/summary": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Katalog fiyat ve durum özeti
         * @description Tüm etkin telefonların güncel fiyat, karşılaştırılabilir değişim, 30 günlük tam kapsamlı dip ve durum özetini tek sorguda döndürür. İsteğe bağlı arama, filtre, sıralama ve sayfalama uygulanabilir; parametresiz istek bütün etkin ürünleri katalog sırasıyla verir.
         */
        get: operations["products_summary_api_v1_products_summary_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/overview": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Ana sayfa özeti: durumlar, markalar, fırsatlar ve son tur
         * @description Durum sayıları, marka dağılımı, platform fiyat liderliği, karşılaştırılabilir en çok düşen 5 ürün, 30 günlük dibe en yakın 5 ürün ve son toplama turunu tek salt okunur işlemde döndürür.
         */
        get: operations["overview_api_v1_overview_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/compare": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * 2–4 telefonun aynı veri anından karşılaştırması
         * @description İstenen sırayla her telefonun ürün detayı cevabını döndürür; bütün ürünler tek salt okunur işlemde okunur. Bilinmeyen ürün 404.
         */
        get: operations["compare_api_v1_compare_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/runs": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Son toplama turları özeti
         * @description Son turların teklif/tükendi/hata sayıları ve hata kodu dağılımını döndürür; iç notlar ve ham hata metinleri dahil edilmez.
         */
        get: operations["recent_runs_api_v1_runs_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/products/{product_key}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Tek telefon detayı, istatistikler ve geçmiş
         * @description Seçili telefonun son tur sonuçlarını, kendi fiyat geçmişini, ayrı Cimri geçmişini ve fiyat istatistiklerini döndürür.
         */
        get: operations["product_api_v1_products__product_key__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/products/{product_key}/prediction": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Kayıtlı ve onaylı indirim tahmini
         * @description Seçili telefonun onaylı güncel gölge tahmin durumunu döndürür; istek sırasında model yüklenmez veya eğitim yapılmaz.
         */
        get: operations["prediction_api_v1_products__product_key__prediction_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/products/{product_key}/shadow-preview": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Gölge tahmin ön izlemesi (kesin değerlendirme öncesi)
         * @description Seçili telefonun resmî gölge kayıtlarındaki en son gününü salt okunur ön izleme olarak döndürür. Resmî gösterim onayı yerine geçmez; istek sırasında model yüklenmez veya eğitim yapılmaz.
         */
        get: operations["shadow_preview_api_v1_products__product_key__shadow_preview_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
}
export type webhooks = Record<string, never>;
export interface components {
    schemas: {
        /** BrandCount */
        BrandCount: {
            /** Brand */
            brand: string;
            /** Products */
            products: number;
            /**
             * Offers
             * @description Bu markada güncel teklifi olan ürün sayısı
             */
            offers: number;
        };
        /** CompareResponse */
        CompareResponse: {
            /** Items */
            items: components["schemas"]["ProductResponse"][];
            /**
             * Generated At
             * Format: date-time
             */
            generated_at: string;
            /**
             * Currency
             * @default TRY
             * @constant
             */
            currency: "TRY";
        };
        /** DeliveryResponse */
        DeliveryResponse: {
            /**
             * Mode
             * @description local: normal kurulum; delivery: Docker teslim kopyası
             * @enum {string}
             */
            mode: "local" | "delivery";
            /**
             * Verified
             * @description Teslim kaydı okunup doğrulandıysa true; local modda false
             */
            verified: boolean;
            /** Database */
            database: string | null;
            /**
             * Captured At
             * @description Veri aktarım zamanı
             */
            captured_at: string | null;
            /**
             * Prepared At
             * @description Kopyanın hazırlanma zamanı
             */
            prepared_at: string | null;
            /** Code Commit */
            code_commit?: string | null;
            /** Bundle Sha256 Short */
            bundle_sha256_short?: string | null;
            /**
             * Generated At
             * Format: date-time
             */
            generated_at: string;
        };
        /** EndpointMetrics */
        EndpointMetrics: {
            /**
             * Route
             * @description Uç şablonu (ör. /api/v1/products/{product_key})
             */
            route: string;
            /** Method */
            method: string;
            /**
             * Count
             * @description Süreç açılışından beri istek sayısı
             */
            count: number;
            /**
             * Window Count
             * @description Süre ölçümüne giren son istek sayısı
             */
            window_count: number;
            /** Avg Ms */
            avg_ms: number;
            /** P95 Ms */
            p95_ms: number;
        };
        /** ErrorCodeCount */
        ErrorCodeCount: {
            /** Code */
            code: string;
            /** Count */
            count: number;
        };
        /** ErrorDetail */
        ErrorDetail: {
            /**
             * Code
             * @description Makinece okunabilir kısa hata kodu
             */
            code: string;
            /**
             * Message
             * @description Kullanıcıya güvenli Türkçe hata açıklaması
             */
            message: string;
        };
        /** ErrorResponse */
        ErrorResponse: {
            detail: components["schemas"]["ErrorDetail"];
        };
        /** ForecastResponse */
        ForecastResponse: {
            /** Probability */
            probability: number;
            /** Model Name */
            model_name: string;
            /**
             * Anchor Day
             * Format: date
             */
            anchor_day: string;
            /**
             * Anchor At
             * Format: date-time
             */
            anchor_at: string;
            /**
             * Reference Price Kurus
             * @description TRY kuruş cinsinden tam sayı (ör. 5724900 = 57.249,00 TL)
             */
            reference_price_kurus: number;
            /**
             * Target Start
             * Format: date
             */
            target_start: string;
            /**
             * Target End
             * Format: date
             */
            target_end: string;
            /**
             * Recorded At
             * Format: date-time
             */
            recorded_at: string;
            /** Listing Count */
            listing_count: number;
        };
        /** HealthResponse */
        HealthResponse: {
            /**
             * Ready
             * @description Veritabanı, okuma rolü ve şema hazır olduğunda true döner
             * @default true
             * @constant
             */
            ready: true;
        };
        /** HistoryResponse */
        HistoryResponse: {
            /** Run Id */
            run_id: number;
            /** Product Id */
            product_id: number;
            /**
             * Run Started At
             * Format: date-time
             */
            run_started_at: string;
            /**
             * Run Finished At
             * Format: date-time
             */
            run_finished_at: string;
            /** Planned Pages */
            planned_pages: number;
            /** Answered Pages */
            answered_pages: number;
            /** Offer Pages */
            offer_pages: number;
            /** Sold Out Pages */
            sold_out_pages: number;
            /** Error Pages */
            error_pages: number;
            /** Best Price */
            best_price: number | null;
            /** Best Listing Id */
            best_listing_id: string | null;
            /** Best Checked At */
            best_checked_at: string | null;
            /** Last Checked At */
            last_checked_at: string | null;
            /** Previous Run Id */
            previous_run_id: number | null;
            /** Previous Best Price */
            previous_best_price: number | null;
            /** Hours Since Previous */
            hours_since_previous: number | null;
            /** Comparable With Previous */
            comparable_with_previous: boolean;
            /** Planned Listing Ids */
            planned_listing_ids: string[];
            /** Partial */
            partial: boolean;
            /** Unchecked Pages */
            unchecked_pages: number;
        };
        /** IndicatorResponse[Annotated[int, FieldInfo(annotation=NoneType, required=True, description='TRY kuruş cinsinden tam sayı (ör. 5724900 = 57.249,00 TL)', metadata=[Gt(gt=0)])]] */
        IndicatorResponse_Annotated_int__FieldInfo_annotation_NoneType__required_True_249_00_TL____metadata__Gt_gt_0_____: {
            /** Value */
            value: number | null;
            /** Reasons */
            reasons: ("no_history" | "incomplete_scope" | "insufficient_period" | "no_prices" | "insufficient_transitions" | "insufficient_days")[];
            /** Period Started At */
            period_started_at: string | null;
            /** Period Ended At */
            period_ended_at: string | null;
            /** Observations */
            observations: number;
        };
        /** ListingResponse */
        ListingResponse: {
            /** Run Id */
            run_id: number;
            /** Listing Id */
            listing_id: string;
            /** Product Id */
            product_id: number;
            /** Platform */
            platform: string;
            /** Platform Name */
            platform_name: string;
            /** Platform Active */
            platform_active: boolean;
            /** Url */
            url: string;
            /** Offer Url */
            offer_url: string | null;
            /** Color */
            color: string;
            /** Listing Active */
            listing_active: boolean;
            /** Checked At */
            checked_at: string | null;
            /** Outcome */
            outcome: ("offer" | "sold_out" | "error") | null;
            /** Current Price */
            current_price: number | null;
            /** Original Price */
            original_price: number | null;
            /** Seller Name */
            seller_name: string | null;
            /** Seller Rating */
            seller_rating: number | null;
            /** Seller Rating Scale */
            seller_rating_scale: number | null;
            /** Stock Status */
            stock_status: ("Stokta Var" | "Kritik Stok" | "Tükendi") | null;
            /** Error Code */
            error_code: string | null;
        };
        /** LivenessResponse */
        LivenessResponse: {
            /**
             * Alive
             * @description API süreci ayakta olduğunda veritabanına gitmeden true döner
             * @default true
             * @constant
             */
            alive: true;
        };
        /** MarketResponse */
        MarketResponse: {
            /**
             * Day
             * Format: date
             */
            day: string;
            /** Price Kurus */
            price_kurus: number | null;
            /**
             * Source
             * @constant
             */
            source: "cimri";
            /** Source Product Id */
            source_product_id: string;
            /** Source Url */
            source_url: string;
            /**
             * Captured At
             * Format: date-time
             */
            captured_at: string;
        };
        /** MetricsResponse */
        MetricsResponse: {
            /**
             * Started At
             * Format: date-time
             */
            started_at: string;
            /** Uptime Seconds */
            uptime_seconds: number;
            /** Total Requests */
            total_requests: number;
            /** Status 2Xx */
            status_2xx: number;
            /** Status 3Xx */
            status_3xx: number;
            /** Status 4Xx */
            status_4xx: number;
            /** Status 5Xx */
            status_5xx: number;
            /**
             * Etag Responses
             * @description ETag taşıyan 200 ve 304 cevapları
             */
            etag_responses: number;
            /**
             * Not Modified
             * @description Gövdesiz 304 cevapları
             */
            not_modified: number;
            /** Not Modified Ratio */
            not_modified_ratio: number | null;
            /** Window Size */
            window_size: number;
            /** Endpoints */
            endpoints: components["schemas"]["EndpointMetrics"][];
            /**
             * Generated At
             * Format: date-time
             */
            generated_at: string;
        };
        /** OverviewCounts */
        OverviewCounts: {
            /**
             * Total
             * @description Etkin ürün sayısı
             */
            total: number;
            /** Offer */
            offer: number;
            /** Sold Out */
            sold_out: number;
            /** Unverified */
            unverified: number;
            /** No History */
            no_history: number;
            /**
             * Stale
             * @description En ucuz fiyatı 18 saatten eski ürün sayısı
             */
            stale: number;
        };
        /** OverviewResponse */
        OverviewResponse: {
            counts: components["schemas"]["OverviewCounts"];
            /** Brands */
            brands: components["schemas"]["BrandCount"][];
            /** Platform Leaders */
            platform_leaders: components["schemas"]["PlatformLeader"][];
            /**
             * Top Drops
             * @description Önceki turla karşılaştırılabilir ve fiyatı düşen en çok 5 ürün (en büyük yüzde düşüş önce)
             */
            top_drops: components["schemas"]["ProductSummaryItem"][];
            /**
             * Near Low
             * @description En ucuz fiyatı 30 günlük dibine oranla en yakın en çok 5 ürün
             */
            near_low: components["schemas"]["ProductSummaryItem"][];
            last_run: components["schemas"]["RunSummaryItem"] | null;
            /**
             * Generated At
             * Format: date-time
             */
            generated_at: string;
            /**
             * Currency
             * @default TRY
             * @constant
             */
            currency: "TRY";
        };
        /** PlatformLeader */
        PlatformLeader: {
            /** Platform */
            platform: string;
            /** Platform Name */
            platform_name: string;
            /**
             * Products
             * @description En ucuz teklifin bu platformda olduğu ürün sayısı
             */
            products: number;
        };
        /** PredictionResponse */
        PredictionResponse: {
            /**
             * State
             * @enum {string}
             */
            state: "closed" | "unavailable" | "insufficient_data" | "available";
            /** Reasons */
            reasons: ("display_closed" | "display_not_approved" | "expected_daily_record_missing" | "history_below_30" | "recent_missing_over_30_percent" | "family_not_in_training")[];
            forecast: components["schemas"]["ForecastResponse"] | null;
            /**
             * Generated At
             * Format: date-time
             */
            generated_at: string;
        };
        /** Product */
        Product: {
            /** Product Id */
            product_id: number;
            /** Product Key */
            product_key: string;
            /** Brand */
            brand: string;
            /** Model */
            model: string;
            /** Storage Gb */
            storage_gb: number;
            /**
             * Active
             * @default true
             */
            active: boolean;
        };
        /** ProductResponse */
        ProductResponse: {
            product: components["schemas"]["Product"];
            /**
             * State
             * @enum {string}
             */
            state: "offer" | "sold_out" | "unverified" | "no_history";
            current: components["schemas"]["HistoryResponse"] | null;
            /** Checks */
            checks: components["schemas"]["ListingResponse"][];
            best_offer: components["schemas"]["ListingResponse"] | null;
            last_successful_offer: components["schemas"]["ListingResponse"] | null;
            /** History */
            history: components["schemas"]["HistoryResponse"][];
            /** Cimri History */
            cimri_history: components["schemas"]["MarketResponse"][];
            statistics: components["schemas"]["StatisticsResponse"];
            /**
             * Generated At
             * Format: date-time
             */
            generated_at: string;
            /**
             * Currency
             * @default TRY
             * @constant
             */
            currency: "TRY";
            /** Price Age Seconds */
            price_age_seconds: number | null;
            /** Is Stale */
            is_stale: boolean | null;
        };
        /** ProductSummaryItem */
        ProductSummaryItem: {
            product: components["schemas"]["Product"];
            /**
             * State
             * @enum {string}
             */
            state: "offer" | "sold_out" | "unverified" | "no_history";
            /** Run Id */
            run_id: number | null;
            /** Best Price */
            best_price: number | null;
            /** Previous Best Price */
            previous_best_price: number | null;
            /** Price Change Kurus */
            price_change_kurus: number | null;
            /** Price Change Pct */
            price_change_pct: number | null;
            /** Comparable With Previous */
            comparable_with_previous: boolean;
            /** Platform */
            platform: string | null;
            /** Platform Name */
            platform_name: string | null;
            /** Seller Name */
            seller_name: string | null;
            /** Stock Status */
            stock_status: ("Stokta Var" | "Kritik Stok" | "Tükendi") | null;
            /** Checked At */
            checked_at: string | null;
            /** Planned Pages */
            planned_pages: number;
            /** Answered Pages */
            answered_pages: number;
            /** Error Pages */
            error_pages: number;
            /** Partial */
            partial: boolean;
            /** Is Stale */
            is_stale: boolean | null;
            /** Low 30D Price */
            low_30d_price: number | null;
            /** Offer Url */
            offer_url: string | null;
            /** Url */
            url: string | null;
        };
        /** ProductSummaryResponse */
        ProductSummaryResponse: {
            /** Items */
            items: components["schemas"]["ProductSummaryItem"][];
            /**
             * Total Count
             * @description Filtreden önce bütün etkin ürün sayısı
             */
            total_count: number;
            /**
             * Filtered Count
             * @description Filtreden geçen ürün sayısı (sayfalamadan önce)
             */
            filtered_count: number;
            /**
             * Generated At
             * Format: date-time
             */
            generated_at: string;
            /**
             * Currency
             * @default TRY
             * @constant
             */
            currency: "TRY";
        };
        /** RunResponse */
        RunResponse: {
            /** Run Id */
            run_id: number;
            /**
             * Trigger
             * @enum {string}
             */
            trigger: "manual" | "scheduled";
            /**
             * Status
             * @enum {string}
             */
            status: "running" | "completed" | "interrupted";
            /**
             * Started At
             * Format: date-time
             */
            started_at: string;
            /** Finished At */
            finished_at: string | null;
            /** Planned Count */
            planned_count: number;
        };
        /** RunSummaryItem */
        RunSummaryItem: {
            /** Run Id */
            run_id: number;
            /**
             * Trigger
             * @enum {string}
             */
            trigger: "manual" | "scheduled";
            /**
             * Status
             * @enum {string}
             */
            status: "running" | "completed" | "interrupted";
            /**
             * Started At
             * Format: date-time
             */
            started_at: string;
            /** Finished At */
            finished_at: string | null;
            /** Duration Seconds */
            duration_seconds: number | null;
            /** Planned Count */
            planned_count: number;
            /** Offer Count */
            offer_count: number;
            /** Sold Out Count */
            sold_out_count: number;
            /** Error Count */
            error_count: number;
            /** Unchecked Count */
            unchecked_count: number;
            /** Error Codes */
            error_codes: components["schemas"]["ErrorCodeCount"][];
        };
        /** RunsResponse */
        RunsResponse: {
            /** Runs */
            runs: components["schemas"]["RunSummaryItem"][];
            /**
             * Generated At
             * Format: date-time
             */
            generated_at: string;
        };
        /** ShadowPreviewForecastResponse */
        ShadowPreviewForecastResponse: {
            /** Probability */
            probability: number;
            /** Model Name */
            model_name: string;
            /**
             * Anchor Day
             * Format: date
             */
            anchor_day: string;
            /**
             * Anchor At
             * Format: date-time
             */
            anchor_at: string;
            /**
             * Reference Price Kurus
             * @description TRY kuruş cinsinden tam sayı (ör. 5724900 = 57.249,00 TL)
             */
            reference_price_kurus: number;
            /**
             * Target Start
             * Format: date
             */
            target_start: string;
            /**
             * Target End
             * Format: date
             */
            target_end: string;
            /**
             * Recorded At
             * Format: date-time
             */
            recorded_at: string;
            /** Listing Count */
            listing_count: number;
            /**
             * Baseline Probability
             * @description Aynı kayıttaki taban oranı (R0) olasılığı
             */
            baseline_probability: number;
            /**
             * Baseline Diff
             * @description Model olasılığı ile taban oranı arasındaki fark
             */
            baseline_diff: number;
        };
        /** ShadowPreviewResponse */
        ShadowPreviewResponse: {
            /**
             * State
             * @enum {string}
             */
            state: "preview" | "insufficient_data" | "unavailable";
            /** Reasons */
            reasons: ("shadow_record_missing" | "history_below_30" | "recent_missing_over_30_percent" | "family_not_in_training")[];
            forecast: components["schemas"]["ShadowPreviewForecastResponse"] | null;
            /**
             * Generated At
             * Format: date-time
             */
            generated_at: string;
        };
        /** StatisticsResponse */
        StatisticsResponse: {
            /** Source Run Id */
            source_run_id: number | null;
            /** Scope Started At */
            scope_started_at: string | null;
            /** Scope Ended At */
            scope_ended_at: string | null;
            /** Scope Runs */
            scope_runs: number;
            /** Planned Listing Ids */
            planned_listing_ids: string[];
            low_30d: components["schemas"]["IndicatorResponse_Annotated_int__FieldInfo_annotation_NoneType__required_True_249_00_TL____metadata__Gt_gt_0_____"];
            high_in_scope: components["schemas"]["IndicatorResponse_Annotated_int__FieldInfo_annotation_NoneType__required_True_249_00_TL____metadata__Gt_gt_0_____"];
            volatility_30d: components["schemas"]["VolatilityResponse"];
        };
        /** StatusResponse */
        StatusResponse: {
            running: components["schemas"]["RunResponse"] | null;
            completed: components["schemas"]["RunResponse"] | null;
        };
        /** VolatilityResponse */
        VolatilityResponse: {
            /** Value */
            value: number | null;
            /** Reasons */
            reasons: ("no_history" | "incomplete_scope" | "insufficient_period" | "no_prices" | "insufficient_transitions" | "insufficient_days")[];
            /** Period Started At */
            period_started_at: string | null;
            /** Period Ended At */
            period_ended_at: string | null;
            /** Observations */
            observations: number;
            /** Transitions */
            transitions: number;
            /** Days */
            days: number;
        };
    };
    responses: never;
    parameters: never;
    requestBodies: never;
    headers: never;
    pathItems: never;
}
export type $defs = Record<string, never>;
export interface operations {
    livez_livez_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LivenessResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Method Not Allowed */
            405: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    health_health_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HealthResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Method Not Allowed */
            405: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    delivery_api_v1_delivery_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DeliveryResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Method Not Allowed */
            405: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    metrics_api_v1_metrics_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["MetricsResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Method Not Allowed */
            405: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    status_api_v1_status_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["StatusResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Method Not Allowed */
            405: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    products_api_v1_products_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Product"][];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Method Not Allowed */
            405: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    products_summary_api_v1_products_summary_get: {
        parameters: {
            query?: {
                /** @description Marka, model ve kapasitede arama; boşlukla ayrılan her kelime bulunmalı (büyük/küçük harf ve Türkçe I/İ/ı farkı yok sayılır) */
                q?: string | null;
                /** @description Marka (büyük/küçük harf duyarsız) */
                brand?: string | null;
                /** @description Depolama kapasitesi (GB) */
                storage_gb?: number | null;
                /** @description Ürünün son tur durumu */
                state?: ("offer" | "sold_out" | "unverified" | "no_history") | null;
                /** @description En ucuz teklifin platform anahtarı (ör. trendyol, hepsiburada) */
                platform?: string | null;
                /** @description En ucuz fiyat sınırı, TRY kuruş (fiyatı olmayan ürün dışlanır) */
                min_price?: number | null;
                /** @description En ucuz fiyat sınırı, TRY kuruş (fiyatı olmayan ürün dışlanır) */
                max_price?: number | null;
                /** @description Sıralama: price_asc/price_desc (en ucuz fiyat), drop_pct (karşılaştırılabilir değişim, en çok düşen önce), near_low_30d (30 günlük dibe oranla en yakın önce), name (marka, model, kapasite). Verilmezse katalog sırası; değeri olmayanlar sona gider. */
                sort?: ("price_asc" | "price_desc" | "drop_pct" | "near_low_30d" | "name") | null;
                /** @description Sayfadaki en çok ürün (1–100); verilmezse tümü */
                limit?: number | null;
                /** @description Atlanacak ürün sayısı (sayfalama) */
                offset?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ProductSummaryResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Method Not Allowed */
            405: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    overview_api_v1_overview_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["OverviewResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Method Not Allowed */
            405: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    compare_api_v1_compare_get: {
        parameters: {
            query: {
                /** @description Virgülle ayrılmış 2–4 farklı ürün anahtarı (ör. apple_iphone_15_128gb,samsung_galaxy_s24_256gb) */
                keys: string;
                /** @description Son kayıtlı veriden geriye gün aralığı (1–366) */
                history_days?: number;
                /** @description Son kayıtlı veriden geriye gün aralığı (1–366) */
                cimri_days?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["CompareResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Method Not Allowed */
            405: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    recent_runs_api_v1_runs_get: {
        parameters: {
            query?: {
                /** @description Listelenecek en son toplama turu sayısı (1–100) */
                limit?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RunsResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Method Not Allowed */
            405: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    product_api_v1_products__product_key__get: {
        parameters: {
            query?: {
                /** @description Son kayıtlı veriden geriye gün aralığı (1–366) */
                history_days?: number;
                /** @description Son kayıtlı veriden geriye gün aralığı (1–366) */
                cimri_days?: number;
            };
            header?: never;
            path: {
                /** @description Ürün anahtarı (ör. apple_iphone_15_128gb) */
                product_key: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ProductResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Method Not Allowed */
            405: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    prediction_api_v1_products__product_key__prediction_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                /** @description Ürün anahtarı (ör. apple_iphone_15_128gb) */
                product_key: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PredictionResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Method Not Allowed */
            405: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    shadow_preview_api_v1_products__product_key__shadow_preview_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                /** @description Ürün anahtarı (ör. apple_iphone_15_128gb) */
                product_key: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ShadowPreviewResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Method Not Allowed */
            405: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
}
