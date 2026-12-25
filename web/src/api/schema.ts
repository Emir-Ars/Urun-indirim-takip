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
    "/api/v1/brands": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Marka kırılımı: ürün, teklif, fiyat aralığı ve kapasiteler
         * @description Etkin telefonları markaya göre toplar: ürün ve güncel teklif sayısı, en ucuz fiyatların en düşüğü/en yükseği ve depolama kapasiteleri. Katalog özetiyle aynı tek salt okunur sorgudan hesaplanır.
         */
        get: operations["brands_api_v1_brands_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/platforms": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Platform kırılımı: fiyat liderliği ve teklif veren ürünler
         * @description Her kayıtlı platform için en ucuz teklifin o platformda olduğu ürün sayısını ve son turunda o platformda fiyatlı teklifi olan ürün sayısını tek salt okunur işlemde döndürür.
         */
        get: operations["platforms_api_v1_platforms_get"];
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
    "/api/v1/products/{product_key}/offers": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Son turun teklifleri ve aykırı fiyat işaretleri
         * @description Seçili telefonun son turdaki bütün sayfalarını döndürür. Fiyatlı teklifler her platformda ayrı değerlendirilir: 5+ teklifte Hampel/MAD, 2–4 teklifte oran kuralıyla aşağı yönlü aykırı fiyatlar işaretlenir; hiçbir teklif silinmez.
         */
        get: operations["product_offers_api_v1_products__product_key__offers_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/products/{product_key}/history": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Kendi fiyat geçmişi (tur bazında)
         * @description Seçili telefonun son turundan geriye `days` gün içindeki tur bazlı en ucuz fiyat geçmişini döndürür.
         */
        get: operations["product_history_api_v1_products__product_key__history_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/products/{product_key}/cimri-history": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Cimri günlük fiyat geçmişi
         * @description Seçili telefonun son Cimri gününden geriye `days` gün içindeki ayrı Cimri fiyat geçmişini döndürür; kendi toplanan fiyatlarla karışmaz.
         */
        get: operations["product_cimri_history_api_v1_products__product_key__cimri_history_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/products/{product_key}/statistics": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Fiyat istatistikleri, platform bazlı 10 günlük dip ve kıtlık oranı
         * @description 30 günlük istatistikleri, ürünün son tamamlanmış turundan geriye 10 gün içindeki tamamlanmış turlarda platform bazlı en düşük fiyatı ve son turun stok/kıtlık özetini aynı veri anından döndürür.
         */
        get: operations["product_statistics_api_v1_products__product_key__statistics_get"];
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
    "/api/v1/seller/overview": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Satıcı özeti: piyasa, öneri bandı ve risk
         * @description Bütün etkin ürünler için en ucuz ve medyan temiz rakip fiyatı, varsayılan tarifeyle maliyetsiz üç fiyat bandı, kıtlık, güven skoru, gölge ön izleme düşüş olasılığı ve uyarı kodlarını tek veri anından döndürür. Gölge kaydı okunamazsa olasılıklar null olur.
         */
        get: operations["seller_overview_api_v1_seller_overview_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/seller/products/{product_key}/pricing-advice": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Çift başabaş ve üç bantlı fiyat önerisi
         * @description Seçili telefon için platform tarifesiyle ekonomik ve nakit başabaşı, hızlı/dengeli/marj fiyat bantlarını, katkı kırılımını, piyasa konumunu, güven skorunu, gölge ön izleme risk sinyalini ve uyarıları döndürür. Tarife alanları verilmezse platform varsayılanı kullanılır.
         */
        get: operations["seller_pricing_advice_api_v1_seller_products__product_key__pricing_advice_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/seller/listings": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Portföydeki ürünler */
        get: operations["list_listings_api_v1_seller_listings_get"];
        put?: never;
        /**
         * Ürünü portföye ekle
         * @description Katalogdaki bir telefonu maliyet ve hedef fiyatıyla kaydeder. Verilmeyen kargo ve hizmet bedeli platform tarifesinden doldurulur. Telefon zaten portföydeyse 409 döner.
         */
        post: operations["create_listing_api_v1_seller_listings_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/seller/listings/{listing_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Tek portföy kaydı */
        get: operations["read_listing_api_v1_seller_listings__listing_id__get"];
        put?: never;
        post?: never;
        /**
         * Ürünü portföyden çıkar
         * @description Kaydı gizler ve açık uyarılarını kapatır; telefon sonra yeniden eklenebilir. `If-Match` kuralı değiştirmedekiyle aynıdır.
         */
        delete: operations["delete_listing_api_v1_seller_listings__listing_id__delete"];
        options?: never;
        head?: never;
        /**
         * Portföy kaydını değiştir
         * @description Yalnız gönderilen alanları değiştirir. `If-Match` başlığında kaydın `version` değeri istenir; kayıt bu arada değiştiyse 412 döner ve hiçbir şey yazılmaz.
         */
        patch: operations["update_listing_api_v1_seller_listings__listing_id__patch"];
        trace?: never;
    };
    "/api/v1/seller/alerts": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Satıcı uyarıları */
        get: operations["list_alerts_api_v1_seller_alerts_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/seller/alerts/{alert_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        /** Uyarıyı kapat */
        patch: operations["dismiss_alert_api_v1_seller_alerts__alert_id__patch"];
        trace?: never;
    };
    "/api/v1/seller/onboarding-jobs": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Yeni telefon ekleme işi başlat
         * @description Telefonu arayıp ilk fiyatlarını toplayacak işi kuyruğa yazar ve hemen döner; ilerleme `Location` adresinden izlenir. Aynı `Idempotency-Key` 24 saat boyunca aynı işi döndürür. Telefonun aktif işi varsa yeni iş yerine o iş döner; telefon zaten katalogdaysa ya da katalogda kapatılmışsa 409 verilir.
         */
        post: operations["create_onboarding_job_api_v1_seller_onboarding_jobs_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/jobs": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Son işler */
        get: operations["list_jobs_api_v1_jobs_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/jobs/{job_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** İşin durumu */
        get: operations["read_job_api_v1_jobs__job_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/jobs/{job_id}/cancel": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * İşi iptal et
         * @description Bekleyen iş hemen iptal olur. Çalışan işte `cancel_requested` true olur ve iş güvenli bir noktada durur. Bitmiş iş için 409 döner.
         */
        post: operations["cancel_job_api_v1_jobs__job_id__cancel_post"];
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
        /** BrandBreakdownItem */
        BrandBreakdownItem: {
            /** Brand */
            brand: string;
            /**
             * Products
             * @description Etkin ürün sayısı
             */
            products: number;
            /**
             * Offers
             * @description Bu markada güncel teklifi olan ürün sayısı
             */
            offers: number;
            /**
             * Min Price
             * @description Markadaki en düşük güncel fiyat
             */
            min_price: number | null;
            /**
             * Max Price
             * @description Markadaki ürünlerin en ucuz fiyatlarının en yükseği
             */
            max_price: number | null;
            /**
             * Storages Gb
             * @description Markadaki depolama kapasiteleri (GB, artan)
             */
            storages_gb: number[];
        };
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
        /** BrandsResponse */
        BrandsResponse: {
            /**
             * Brands
             * @description Ürün sayısına göre azalan; eşitlikte marka adı sırası
             */
            brands: components["schemas"]["BrandBreakdownItem"][];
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
        /** JobErrorResponse */
        JobErrorResponse: {
            /**
             * Code
             * @description Sabit hata kodu
             */
            code: string;
            /**
             * Message
             * @description Satıcıya gösterilecek neden
             */
            message: string;
        };
        /** JobResponse */
        JobResponse: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Job Type
             * @enum {string}
             */
            job_type: "onboard_product" | "refresh_product";
            /**
             * Status
             * @enum {string}
             */
            status: "queued" | "running" | "succeeded" | "failed" | "cancelled";
            /**
             * Stage
             * @description Adım: queued, waiting_schedule, waiting_lock, retrying, interrupted (kuyrukta); starting, discovering, saving, collecting (çalışırken); bitince durumla aynı
             */
            stage: string;
            /** Progress Pct */
            progress_pct: number;
            /** Attempt */
            attempt: number;
            /** Max Attempts */
            max_attempts: number;
            /**
             * Cancel Requested
             * @description Çalışan işten durması istendi; iş güvenli bir noktada durur
             */
            cancel_requested: boolean;
            /** @description Telefon ekleme işinin hedefi; diğer işlerde null */
            target: components["schemas"]["OnboardingTarget"] | null;
            /** @description Yalnız başarılı işte dolu */
            result: components["schemas"]["JobResultResponse"] | null;
            /** @description Son hatanın nedeni; iş yeniden denenecekse de doludur */
            error: components["schemas"]["JobErrorResponse"] | null;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Started At */
            started_at: string | null;
            /** Completed At */
            completed_at: string | null;
        };
        /** JobResultResponse */
        JobResultResponse: {
            /**
             * Product Key
             * @description Eklenen veya yenilenen telefon
             */
            product_key: string;
            /** Run Id */
            run_id: number;
            /**
             * Offers
             * @description Fiyat okunan sayfa
             */
            offers: number;
            /**
             * Sold Out
             * @description Tükendi olan sayfa
             */
            sold_out: number;
            /**
             * Errors
             * @description Okunamayan sayfa
             */
            errors: number;
        };
        /** JobsResponse */
        JobsResponse: {
            /**
             * Items
             * @description En yeni önce
             */
            items: components["schemas"]["JobResponse"][];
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
        /** OfferSummaryResponse */
        OfferSummaryResponse: {
            /**
             * Total Listings
             * @description Son turda planlanan sayfa sayısı
             */
            total_listings: number;
            /**
             * In Stock Count
             * @description Teklifi 'Stokta Var' olan sayfalar
             */
            in_stock_count: number;
            /**
             * Critical Stock Count
             * @description Teklifi 'Kritik Stok' olanlar
             */
            critical_stock_count: number;
            /** Sold Out Count */
            sold_out_count: number;
            /** Error Count */
            error_count: number;
            /**
             * Scarcity Ratio
             * @description Kıtlık oranı: min(1, (tükendi + 0,5 × kritik stok) / toplam); sayfa yoksa 0
             */
            scarcity_ratio: number;
        };
        /** OfferWithOutlierResponse */
        OfferWithOutlierResponse: {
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
            /**
             * Is Outlier
             * @description Fiyat, aynı kümedeki tekliflere göre aşağı yönlü aykırıysa true
             */
            is_outlier: boolean;
            /**
             * Outlier Reason
             * @description hampel_low: 5+ teklifte Hampel/MAD kuralı; ratio_low: 2–4 teklifte en düşük fiyat ikinciye veya 30 günlük dibe göre fazla düşük
             */
            outlier_reason: ("hampel_low" | "ratio_low") | null;
        };
        /** OnboardingAcceptedResponse */
        OnboardingAcceptedResponse: {
            job: components["schemas"]["JobResponse"];
            /**
             * Created
             * @description false: aynı telefonun bekleyen veya çalışan işi döndü
             */
            created: boolean;
        };
        /** OnboardingTarget */
        OnboardingTarget: {
            /** Brand */
            brand: string;
            /** Model */
            model: string;
            /**
             * Storage Gb
             * @enum {integer}
             */
            storage_gb: 16 | 32 | 64 | 128 | 256 | 512 | 1024 | 2048;
            /**
             * Network
             * @description Aynı adlı 4G/5G modelleri ayırmak için
             */
            network?: ("4G" | "5G") | null;
            /**
             * Exclude Terms
             * @description Başlığında geçerse elenecek ifadeler (ör. "5G")
             */
            exclude_terms?: string[];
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
        /** PlatformBreakdownItem */
        PlatformBreakdownItem: {
            /** Platform */
            platform: string;
            /** Platform Name */
            platform_name: string;
            /**
             * Leader Products
             * @description En ucuz teklifi bu platformda olan etkin ürün sayısı
             */
            leader_products: number;
            /**
             * Offered Products
             * @description Son turunda bu platformda fiyatlı teklifi olan etkin ürün sayısı
             */
            offered_products: number;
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
        /** PlatformLow10dResponse */
        PlatformLow10dResponse: {
            /** Platform */
            platform: string;
            /** Platform Name */
            platform_name: string;
            /**
             * Low 10D Kurus
             * @description Son 10 günde tamamlanmış turlardaki en düşük teklif fiyatı
             */
            low_10d_kurus: number;
            /**
             * Observations
             * @description Pencere içindeki fiyatlı teklif kontrolü sayısı
             */
            observations: number;
            /**
             * Period Started At
             * Format: date-time
             * @description Pencere içindeki ilk gözlem (pencere ürünün son tamamlanmış turundan geriye 10 gün)
             */
            period_started_at: string;
            /**
             * Period Ended At
             * Format: date-time
             * @description Pencere içindeki son gözlem
             */
            period_ended_at: string;
        };
        /** PlatformsResponse */
        PlatformsResponse: {
            /**
             * Platforms
             * @description Fiyat liderliğine, sonra teklif veren ürün sayısına göre azalan; eşitlikte platform anahtarı sırası
             */
            platforms: components["schemas"]["PlatformBreakdownItem"][];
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
        /** ProductCimriHistoryResponse */
        ProductCimriHistoryResponse: {
            product: components["schemas"]["Product"];
            /** Days */
            days: number;
            /**
             * Points
             * @description Son Cimri gününden geriye istenen gün aralığındaki günlük fiyatlar
             */
            points: components["schemas"]["MarketResponse"][];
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
        /** ProductHistoryResponse */
        ProductHistoryResponse: {
            product: components["schemas"]["Product"];
            /** Days */
            days: number;
            /**
             * Points
             * @description Ürünün son turundan geriye istenen gün aralığındaki turlar
             */
            points: components["schemas"]["HistoryResponse"][];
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
        /** ProductOffersResponse */
        ProductOffersResponse: {
            product: components["schemas"]["Product"];
            /**
             * State
             * @enum {string}
             */
            state: "offer" | "sold_out" | "unverified" | "no_history";
            /**
             * Run Id
             * @description Ürünün son toplama turu
             */
            run_id: number | null;
            /**
             * Checked At
             * @description Son turda bu ürünün en geç kontrol edildiği zaman
             */
            checked_at: string | null;
            /** @description Ürünün son turdaki kayıtlı en ucuz teklifi; platform süzgecinden ve aykırılık işaretinden bağımsızdır */
            best_offer: components["schemas"]["ListingResponse"] | null;
            /** Offers */
            offers: components["schemas"]["OfferWithOutlierResponse"][];
            /**
             * Total Count
             * @description Platform süzgecinden sonra, aykırılar çıkarılmadan önceki sayfa sayısı
             */
            total_count: number;
            /**
             * Outlier Count
             * @description Tespit edilen aykırı teklif sayısı; include_outliers=false ile aykırılar listeden çıkarılsa da bu sayı korunur
             */
            outlier_count: number;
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
        /** ProductStatisticsResponse */
        ProductStatisticsResponse: {
            product: components["schemas"]["Product"];
            statistics: components["schemas"]["StatisticsResponse"];
            /**
             * Platform Low 10D
             * @description Fiyat Etiketi Yönetmeliği'nin 10 gün kuralına uygun, platform bazlı son 10 günlük en düşük fiyat
             */
            platform_low_10d: components["schemas"]["PlatformLow10dResponse"][];
            offer_summary: components["schemas"]["OfferSummaryResponse"];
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
        /** SellerAlertResponse */
        SellerAlertResponse: {
            /** Id */
            id: number;
            /** Listing Id */
            listing_id: number | null;
            /** Product Key */
            product_key: string | null;
            /** Alert Type */
            alert_type: string;
            /**
             * Severity
             * @enum {string}
             */
            severity: "info" | "warning" | "critical";
            /** Payload */
            payload: {
                [key: string]: unknown;
            };
            /**
             * Status
             * @enum {string}
             */
            status: "open" | "dismissed" | "resolved";
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Resolved At */
            resolved_at: string | null;
        };
        /** SellerAlertUpdate */
        SellerAlertUpdate: {
            /**
             * Status
             * @constant
             */
            status: "dismissed";
        };
        /** SellerAlertsResponse */
        SellerAlertsResponse: {
            /**
             * Items
             * @description En yeni önce
             */
            items: components["schemas"]["SellerAlertResponse"][];
        };
        /** SellerBandResponse */
        SellerBandResponse: {
            /**
             * Strategy
             * @enum {string}
             */
            strategy: "fast" | "balanced" | "margin";
            /**
             * Recommended Price Kurus
             * @description Sonu *99 TL ile biten öneri
             */
            recommended_price_kurus: number;
            /** Diff Vs Target Kurus */
            diff_vs_target_kurus: number | null;
            economics: components["schemas"]["SellerEconomicsResponse"];
            breakdown: components["schemas"]["SellerBreakdownResponse"];
            position: components["schemas"]["SellerPositionResponse"];
            /** Rationale */
            rationale: string;
        };
        /** SellerBandsResponse */
        SellerBandsResponse: {
            fast: components["schemas"]["SellerBandResponse"];
            balanced: components["schemas"]["SellerBandResponse"];
            margin: components["schemas"]["SellerBandResponse"];
        };
        /** SellerBreakdownResponse */
        SellerBreakdownResponse: {
            /**
             * Anchor Kurus
             * @description TRY kuruş; negatif olabilir
             */
            anchor_kurus: number;
            /**
             * Scarcity Premium Kurus
             * @description TRY kuruş; negatif olabilir
             */
            scarcity_premium_kurus: number;
            /**
             * Drop Risk Adjustment Kurus
             * @description TRY kuruş; negatif olabilir
             */
            drop_risk_adjustment_kurus: number;
            /**
             * Volatility Buffer Kurus
             * @description TRY kuruş; negatif olabilir
             */
            volatility_buffer_kurus: number;
            /**
             * Gap Recovery Kurus
             * @description TRY kuruş; negatif olabilir
             */
            gap_recovery_kurus: number;
            /**
             * Positioning Kurus
             * @description TRY kuruş; negatif olabilir
             */
            positioning_kurus: number;
            /**
             * Raw Kurus
             * @description Taban/tavan ve yuvarlamadan önceki ham fiyat (en az 1 TL)
             */
            raw_kurus: number;
        };
        /** SellerBreakevenResponse */
        SellerBreakevenResponse: {
            /**
             * Floor Econ Kurus
             * @description Ekonomik başabaş (KDV ve iade riski dahil); maliyet yoksa null
             */
            floor_econ_kurus: number | null;
            /**
             * Floor Cash Kurus
             * @description Nakit başabaş (stopaj dahil, öneri tabanı); maliyet yoksa null
             */
            floor_cash_kurus: number | null;
            /** @description Hedef fiyat verildiyse o fiyattaki ekonomi */
            target_economics: components["schemas"]["SellerEconomicsResponse"] | null;
        };
        /** SellerConfidenceResponse */
        SellerConfidenceResponse: {
            /** Score */
            score: number;
            /**
             * Level
             * @enum {string}
             */
            level: "high" | "medium" | "low";
            /**
             * C N
             * @description Temiz teklif sayısı bileşeni
             */
            c_n: number;
            /**
             * C Fresh
             * @description Veri tazeliği bileşeni
             */
            c_fresh: number;
            /**
             * C Disp
             * @description Fiyat dağınıklığı bileşeni
             */
            c_disp: number;
            /**
             * C Plat
             * @description Platform çeşitliliği bileşeni
             */
            c_plat: number;
            /**
             * C Hist
             * @description Geçmiş uzunluğu bileşeni
             */
            c_hist: number;
        };
        /** SellerEconomicsResponse */
        SellerEconomicsResponse: {
            /**
             * Price Kurus
             * @description TRY kuruş cinsinden tam sayı (ör. 5724900 = 57.249,00 TL)
             */
            price_kurus: number;
            /**
             * Commission Kurus
             * @description TRY kuruş; negatif olabilir
             */
            commission_kurus: number;
            /** Shipping Kurus */
            shipping_kurus: number;
            /** Service Fee Kurus */
            service_fee_kurus: number;
            /**
             * Withholding Kurus
             * @description TRY kuruş; negatif olabilir
             */
            withholding_kurus: number;
            /**
             * Net Payout Kurus
             * @description Komisyon, kargo, hizmet bedeli ve stopaj sonrası hakediş
             */
            net_payout_kurus: number;
            /**
             * Net Profit Ex Vat Kurus
             * @description KDV hariç net kâr; maliyet yoksa null
             */
            net_profit_ex_vat_kurus: number | null;
            /**
             * Net Margin Pct
             * @description KDV hariç net kâr / KDV hariç ciro (0,12 = %12); maliyet yoksa null
             */
            net_margin_pct: number | null;
            /**
             * Cash Surplus Kurus
             * @description Hakediş eksi KDV dahil maliyet; maliyet yoksa null
             */
            cash_surplus_kurus: number | null;
        };
        /**
         * SellerListingCreate
         * @description Verilmeyen kargo, hizmet bedeli ve KDV seçimi platform tarifesinden dolar.
         */
        SellerListingCreate: {
            /** Product Key */
            product_key: string;
            /**
             * Target Price Kurus
             * @description TRY kuruş, KDV dahil
             */
            target_price_kurus: number;
            /** Platform */
            platform?: string | null;
            /** Cost Inc Vat Kurus */
            cost_inc_vat_kurus?: number | null;
            /**
             * Commission Rate Override
             * @description Verilmezse platform varsayılanı kullanılır
             */
            commission_rate_override?: number | null;
            /** Commission Includes Vat */
            commission_includes_vat?: boolean | null;
            /** Shipping Inc Vat Kurus */
            shipping_inc_vat_kurus?: number | null;
            /** Service Fee Inc Vat Kurus */
            service_fee_inc_vat_kurus?: number | null;
            /**
             * Is Same Day Ship
             * @default false
             */
            is_same_day_ship: boolean;
            /**
             * Return Risk Rate
             * @default 0
             */
            return_risk_rate: number;
            /**
             * Min Net Margin
             * @default 0
             */
            min_net_margin: number;
            /**
             * Strategy Mode
             * @default balanced
             * @enum {string}
             */
            strategy_mode: "fast" | "balanced" | "margin";
            /**
             * Is Refurbished
             * @default false
             */
            is_refurbished: boolean;
        };
        /** SellerListingResponse */
        SellerListingResponse: {
            /** Id */
            id: number;
            /**
             * Version
             * @description Değiştirme ve silmede `If-Match: "<version>"` olarak gönderilir
             */
            version: number;
            product: components["schemas"]["Product"];
            /** Platform */
            platform: string | null;
            /**
             * Target Price Kurus
             * @description TRY kuruş, KDV dahil
             */
            target_price_kurus: number;
            /** Cost Inc Vat Kurus */
            cost_inc_vat_kurus: number | null;
            /** Commission Rate Override */
            commission_rate_override: number | null;
            /** Commission Includes Vat */
            commission_includes_vat: boolean;
            /**
             * Shipping Inc Vat Kurus
             * @description TRY kuruş, KDV dahil
             */
            shipping_inc_vat_kurus: number;
            /**
             * Service Fee Inc Vat Kurus
             * @description TRY kuruş, KDV dahil
             */
            service_fee_inc_vat_kurus: number;
            /** Is Same Day Ship */
            is_same_day_ship: boolean;
            /** Return Risk Rate */
            return_risk_rate: number;
            /** Min Net Margin */
            min_net_margin: number;
            /**
             * Strategy Mode
             * @enum {string}
             */
            strategy_mode: "fast" | "balanced" | "margin";
            /** Is Refurbished */
            is_refurbished: boolean;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /**
         * SellerListingUpdate
         * @description Yalnız gönderilen alanlar değişir; `null` yalnız boş olabilen alanı siler.
         */
        SellerListingUpdate: {
            /** Target Price Kurus */
            target_price_kurus?: number | null;
            /** Platform */
            platform?: string | null;
            /** Cost Inc Vat Kurus */
            cost_inc_vat_kurus?: number | null;
            /** Commission Rate Override */
            commission_rate_override?: number | null;
            /** Commission Includes Vat */
            commission_includes_vat?: boolean | null;
            /** Shipping Inc Vat Kurus */
            shipping_inc_vat_kurus?: number | null;
            /** Service Fee Inc Vat Kurus */
            service_fee_inc_vat_kurus?: number | null;
            /** Is Same Day Ship */
            is_same_day_ship?: boolean | null;
            /** Return Risk Rate */
            return_risk_rate?: number | null;
            /** Min Net Margin */
            min_net_margin?: number | null;
            /** Strategy Mode */
            strategy_mode?: ("fast" | "balanced" | "margin") | null;
            /** Is Refurbished */
            is_refurbished?: boolean | null;
        };
        /** SellerListingsResponse */
        SellerListingsResponse: {
            /**
             * Items
             * @description Son değişen önce
             */
            items: components["schemas"]["SellerListingResponse"][];
        };
        /** SellerMarketSummaryResponse */
        SellerMarketSummaryResponse: {
            /** Platform */
            platform: string | null;
            /**
             * P1 Kurus
             * @description En ucuz temiz teklif
             */
            p1_kurus: number | null;
            /**
             * P2 Kurus
             * @description İkinci en ucuz temiz teklif
             */
            p2_kurus: number | null;
            /**
             * P Med Kurus
             * @description Temiz tekliflerin medyanı
             */
            p_med_kurus: number | null;
            /** Low 30D Kurus */
            low_30d_kurus: number | null;
            /** High 30D Kurus */
            high_30d_kurus: number | null;
            /**
             * Volatility 30D
             * @description Günlük log değişimlerin standart sapması (yüzde)
             */
            volatility_30d: number | null;
            /** Scarcity Ratio */
            scarcity_ratio: number;
            /**
             * Clean Count
             * @description Aykırılar dışındaki fiyatlı teklif sayısı
             */
            clean_count: number;
            /** Outlier Count */
            outlier_count: number;
            /** Platform Low 10D */
            platform_low_10d: components["schemas"]["PlatformLow10dResponse"][];
        };
        /** SellerOverviewItem */
        SellerOverviewItem: {
            product: components["schemas"]["Product"];
            /**
             * State
             * @enum {string}
             */
            state: "offer" | "sold_out" | "unverified" | "no_history";
            /**
             * Market Min Kurus
             * @description En ucuz temiz teklif
             */
            market_min_kurus: number | null;
            /**
             * Market Median Kurus
             * @description Temiz tekliflerin medyanı
             */
            market_median_kurus: number | null;
            /** Recommended Fast Kurus */
            recommended_fast_kurus: number | null;
            /** Recommended Balanced Kurus */
            recommended_balanced_kurus: number | null;
            /** Recommended Margin Kurus */
            recommended_margin_kurus: number | null;
            /** Scarcity Ratio */
            scarcity_ratio: number;
            /** Active Competitor Count */
            active_competitor_count: number;
            /** Outlier Count */
            outlier_count: number;
            /**
             * Drop Probability
             * @description Gölge ön izleme olasılığı; gösterilemiyorsa null
             */
            drop_probability: number | null;
            /**
             * Shadow State
             * @enum {string}
             */
            shadow_state: "preview" | "insufficient_data" | "unavailable";
            /** Shadow Reasons */
            shadow_reasons: ("shadow_record_missing" | "history_below_30" | "recent_missing_over_30_percent" | "family_not_in_training" | "shadow_read_error")[];
            /** Natural Frequency Out Of 10 */
            natural_frequency_out_of_10: number | null;
            /** Confidence Score */
            confidence_score: number;
            /**
             * Confidence Level
             * @enum {string}
             */
            confidence_level: "high" | "medium" | "low";
            /**
             * Platform Low 10D
             * @description Platformlar arasındaki en düşük 10 günlük dip
             */
            platform_low_10d: number | null;
            /** Warning Codes */
            warning_codes: ("cost_missing" | "price_war_below_floor" | "target_below_floor" | "high_drop_risk" | "single_competitor" | "no_active_competitors" | "high_scarcity" | "cross_platform_gap" | "credit_threshold_40k" | "ten_day_rule_reference" | "stale_data")[];
            /** Is Stale */
            is_stale: boolean | null;
            /** Checked At */
            checked_at: string | null;
        };
        /** SellerOverviewResponse */
        SellerOverviewResponse: {
            /**
             * Items
             * @description Katalog sırasında
             */
            items: components["schemas"]["SellerOverviewItem"][];
            totals: components["schemas"]["SellerOverviewTotals"];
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
        /** SellerOverviewTotals */
        SellerOverviewTotals: {
            /** Total Products */
            total_products: number;
            /**
             * Ready Advice Count
             * @description Fiyat bandı üretilebilen ürünler
             */
            ready_advice_count: number;
            /**
             * High Drop Risk Count
             * @description Düşüş olasılığı %50 ve üzeri
             */
            high_drop_risk_count: number;
            /**
             * High Scarcity Count
             * @description Kıtlık oranı 0,70 ve üzeri
             */
            high_scarcity_count: number;
            /**
             * Stale Count
             * @description En ucuz fiyatı 18 saatten eski ürünler
             */
            stale_count: number;
        };
        /** SellerPositionResponse */
        SellerPositionResponse: {
            /**
             * Price Kurus
             * @description TRY kuruş cinsinden tam sayı (ör. 5724900 = 57.249,00 TL)
             */
            price_kurus: number;
            /**
             * Rank
             * @description Temiz rakipler arasındaki sıra (1 = en ucuz)
             */
            rank: number;
            /** Total Active Competitors */
            total_active_competitors: number;
            /** Cheaper Count */
            cheaper_count: number;
            /** Diff Vs Min Kurus */
            diff_vs_min_kurus: number | null;
            /**
             * Diff Vs Min Pct
             * @description En ucuz temiz rakibe göre oran (0,02 = %2)
             */
            diff_vs_min_pct: number | null;
        };
        /** SellerPricingAdviceResponse */
        SellerPricingAdviceResponse: {
            product: components["schemas"]["Product"];
            /**
             * State
             * @enum {string}
             */
            state: "offer" | "sold_out" | "unverified" | "no_history";
            applied_tariff: components["schemas"]["SellerTariffResponse"];
            market_summary: components["schemas"]["SellerMarketSummaryResponse"];
            /** Offers */
            offers: components["schemas"]["OfferWithOutlierResponse"][];
            breakeven: components["schemas"]["SellerBreakevenResponse"];
            /** @description Rakip ve geçmiş fiyatı yoksa null */
            bands: components["schemas"]["SellerBandsResponse"] | null;
            /**
             * Recommended Strategy
             * @default balanced
             * @constant
             */
            recommended_strategy: "balanced";
            confidence: components["schemas"]["SellerConfidenceResponse"];
            risk_signal: components["schemas"]["SellerRiskSignalResponse"];
            /** Warnings */
            warnings: components["schemas"]["SellerWarningResponse"][];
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
        /** SellerRiskSignalResponse */
        SellerRiskSignalResponse: {
            /**
             * State
             * @enum {string}
             */
            state: "preview" | "insufficient_data" | "unavailable";
            /** Reasons */
            reasons: ("shadow_record_missing" | "history_below_30" | "recent_missing_over_30_percent" | "family_not_in_training" | "shadow_read_error")[];
            /**
             * Probability
             * @description Piyasa dibinin 7 günde %5+ düşme olasılığı (gölge ön izleme)
             */
            probability: number | null;
            /** Baseline Probability */
            baseline_probability: number | null;
            /** Baseline Diff */
            baseline_diff: number | null;
            /** Natural Frequency Out Of 10 */
            natural_frequency_out_of_10: number | null;
            /** Natural Frequency Text */
            natural_frequency_text: string | null;
            /** Anchor Day */
            anchor_day: string | null;
            /** Target Start */
            target_start: string | null;
            /** Target End */
            target_end: string | null;
            /**
             * Is Shadow Preview
             * @description Olasılık resmî onaylı tahmin değil, gölge ön izlemedir
             */
            is_shadow_preview: boolean;
        };
        /** SellerTariffResponse */
        SellerTariffResponse: {
            /**
             * Platform
             * @description Seçilen platform; verilmezse bütün platformlar birlikte
             */
            platform: string | null;
            /**
             * Tariff Key
             * @description Kullanılan varsayılan tarife (bilinmeyen: default)
             */
            tariff_key: string;
            /** Commission Rate */
            commission_rate: number;
            /** Commission Includes Vat */
            commission_includes_vat: boolean;
            /**
             * Effective Commission Rate
             * @description KDV dahil fiyata uygulanan etkin komisyon oranı
             */
            effective_commission_rate: number;
            /** Shipping Inc Vat Kurus */
            shipping_inc_vat_kurus: number;
            /** Service Fee Inc Vat Kurus */
            service_fee_inc_vat_kurus: number;
            /** Is Same Day Ship */
            is_same_day_ship: boolean;
            /** Return Risk Rate */
            return_risk_rate: number;
            /** Min Net Margin */
            min_net_margin: number;
            /** Vat Rate */
            vat_rate: number;
            /**
             * Withholding Rate
             * @description E-ticaret stopaj oranı (KDV hariç)
             */
            withholding_rate: number;
        };
        /** SellerWarningResponse */
        SellerWarningResponse: {
            /**
             * Code
             * @enum {string}
             */
            code: "cost_missing" | "price_war_below_floor" | "target_below_floor" | "high_drop_risk" | "single_competitor" | "no_active_competitors" | "high_scarcity" | "cross_platform_gap" | "credit_threshold_40k" | "ten_day_rule_reference" | "stale_data";
            /**
             * Severity
             * @enum {string}
             */
            severity: "info" | "warning" | "critical";
            /**
             * Message
             * @description Türkçe kısa açıklama
             */
            message: string;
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
    brands_api_v1_brands_get: {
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
                    "application/json": components["schemas"]["BrandsResponse"];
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
    platforms_api_v1_platforms_get: {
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
                    "application/json": components["schemas"]["PlatformsResponse"];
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
    product_offers_api_v1_products__product_key__offers_get: {
        parameters: {
            query?: {
                /** @description Yalnız bu platformun sayfaları (ör. trendyol, hepsiburada); verilmezse her platform ayrı küme olarak değerlendirilir */
                platform?: string | null;
                /** @description false ise aykırı işaretli teklifler listeden çıkarılır; outlier_count yine tespit edilen sayıyı verir */
                include_outliers?: boolean;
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
                    "application/json": components["schemas"]["ProductOffersResponse"];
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
    product_history_api_v1_products__product_key__history_get: {
        parameters: {
            query?: {
                /** @description Son kayıtlı veriden geriye gün aralığı (1–366) */
                days?: number;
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
                    "application/json": components["schemas"]["ProductHistoryResponse"];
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
    product_cimri_history_api_v1_products__product_key__cimri_history_get: {
        parameters: {
            query?: {
                /** @description Son kayıtlı veriden geriye gün aralığı (1–366) */
                days?: number;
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
                    "application/json": components["schemas"]["ProductCimriHistoryResponse"];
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
    product_statistics_api_v1_products__product_key__statistics_get: {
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
                    "application/json": components["schemas"]["ProductStatisticsResponse"];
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
    seller_overview_api_v1_seller_overview_get: {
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
                    "application/json": components["schemas"]["SellerOverviewResponse"];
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
    seller_pricing_advice_api_v1_seller_products__product_key__pricing_advice_get: {
        parameters: {
            query?: {
                /** @description En ucuz teklifin platform anahtarı (ör. trendyol, hepsiburada) */
                platform?: string | null;
                /** @description TRY kuruş, KDV dahil */
                target_price_kurus?: number | null;
                /** @description TRY kuruş, KDV dahil */
                cost_inc_vat_kurus?: number | null;
                /** @description TRY kuruş, KDV dahil; verilmezse platform varsayılanı */
                shipping_inc_vat_kurus?: number | null;
                /** @description TRY kuruş, KDV dahil; verilmezse platform varsayılanı */
                service_fee_inc_vat_kurus?: number | null;
                /** @description Komisyon oranı (0,07 = %7) */
                commission_rate?: number | null;
                /** @description Komisyon oranı KDV dahil fiyata mı uygulanır */
                commission_includes_vat?: boolean;
                /** @description Aynı gün kargo (Trendyol hizmet bedeli indirimi) */
                is_same_day_ship?: boolean;
                /** @description İade riski oranı */
                return_risk_rate?: number;
                /** @description İstenen en düşük net marj */
                min_net_margin?: number;
                /** @description Yenilenmiş ürün (kredi eşiği uyarısı verilmez) */
                is_refurbished?: boolean;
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
                    "application/json": components["schemas"]["SellerPricingAdviceResponse"];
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
    list_listings_api_v1_seller_listings_get: {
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
                    "application/json": components["schemas"]["SellerListingsResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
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
    create_listing_api_v1_seller_listings_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SellerListingCreate"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SellerListingResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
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
            /** @description Conflict */
            409: {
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
    read_listing_api_v1_seller_listings__listing_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                /** @description Kayıt numarası */
                listing_id: number;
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
                    "application/json": components["schemas"]["SellerListingResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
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
    delete_listing_api_v1_seller_listings__listing_id__delete: {
        parameters: {
            query?: never;
            header?: {
                /** @description Kaydın bilinen sürümü, tırnak içinde (ör. `"3"`) */
                "if-match"?: string | null;
            };
            path: {
                /** @description Kayıt numarası */
                listing_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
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
            /** @description Precondition Failed */
            412: {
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
            /** @description Precondition Required */
            428: {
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
    update_listing_api_v1_seller_listings__listing_id__patch: {
        parameters: {
            query?: never;
            header?: {
                /** @description Kaydın bilinen sürümü, tırnak içinde (ör. `"3"`) */
                "if-match"?: string | null;
            };
            path: {
                /** @description Kayıt numarası */
                listing_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SellerListingUpdate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SellerListingResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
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
            /** @description Precondition Failed */
            412: {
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
            /** @description Precondition Required */
            428: {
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
    list_alerts_api_v1_seller_alerts_get: {
        parameters: {
            query?: {
                /** @description Uyarı durumu */
                status?: "open" | "dismissed" | "resolved";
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
                    "application/json": components["schemas"]["SellerAlertsResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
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
    dismiss_alert_api_v1_seller_alerts__alert_id__patch: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                /** @description Kayıt numarası */
                alert_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SellerAlertUpdate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SellerAlertResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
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
            /** @description Conflict */
            409: {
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
    create_onboarding_job_api_v1_seller_onboarding_jobs_post: {
        parameters: {
            query?: never;
            header: {
                /** @description İstemcinin her yeni istek için ürettiği tekil değer (ör. UUID) */
                "idempotency-key": string;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["OnboardingTarget"];
            };
        };
        responses: {
            /** @description Successful Response */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["OnboardingAcceptedResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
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
            /** @description Conflict */
            409: {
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
    list_jobs_api_v1_jobs_get: {
        parameters: {
            query?: {
                /** @description İş durumu */
                status?: ("queued" | "running" | "succeeded" | "failed" | "cancelled") | null;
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
                    "application/json": components["schemas"]["JobsResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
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
    read_job_api_v1_jobs__job_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                job_id: string;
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
                    "application/json": components["schemas"]["JobResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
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
    cancel_job_api_v1_jobs__job_id__cancel_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                job_id: string;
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
                    "application/json": components["schemas"]["JobResponse"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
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
            /** @description Conflict */
            409: {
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
