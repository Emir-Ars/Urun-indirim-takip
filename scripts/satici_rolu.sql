BEGIN;
SET LOCAL lock_timeout = '3s';

DO $setup$
DECLARE
    database_name text := current_database();
    seller_name text;
    seller_role record;
    object_name text;
    read_relations text[] := ARRAY[
        'schema_migrations', 'platforms', 'products', 'listings',
        'collection_runs', 'listing_checks', 'product_run_prices', 'market_history'
    ];
    upsert_tables text[] := ARRAY[
        'seller_listings', 'scrape_jobs', 'price_recommendations', 'seller_alerts'
    ];
    all_seller_tables text[] := ARRAY[
        'seller_listings', 'scrape_jobs', 'idempotency_keys',
        'price_recommendations', 'seller_alerts'
    ];
    identity_sequences text[] := ARRAY[
        'seller_listings_id_seq', 'price_recommendations_id_seq', 'seller_alerts_id_seq'
    ];
BEGIN
    IF database_name = 'fiyat_takip' THEN
        seller_name := 'fiyat_takip_seller';
    ELSIF database_name LIKE '%\_test' ESCAPE '\' THEN
        seller_name := 'fiyat_takip_seller_test';
    ELSE
        RAISE EXCEPTION 'Satıcı rolü yalnız fiyat_takip veya _test veritabanında kurulabilir';
    END IF;

    FOREACH object_name IN ARRAY read_relations || all_seller_tables || identity_sequences LOOP
        IF to_regclass(format('public.%I', object_name)) IS NULL THEN
            RAISE EXCEPTION 'Önce 001–006 uygulanmalı; eksik nesne: %', object_name;
        END IF;
    END LOOP;

    SELECT * INTO seller_role FROM pg_roles WHERE rolname = seller_name;
    IF NOT FOUND THEN
        EXECUTE format(
            'CREATE ROLE %I LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS',
            seller_name
        );
        SELECT * INTO seller_role FROM pg_roles WHERE rolname = seller_name;
    END IF;

    IF NOT seller_role.rolcanlogin OR seller_role.rolsuper OR seller_role.rolcreatedb
       OR seller_role.rolcreaterole OR seller_role.rolinherit OR seller_role.rolreplication
       OR seller_role.rolbypassrls THEN
        RAISE EXCEPTION 'Mevcut satıcı rolünün yetkileri uygun değil: %', seller_name;
    END IF;
    IF EXISTS (SELECT 1 FROM pg_auth_members WHERE member = seller_role.oid)
       OR EXISTS (SELECT 1 FROM pg_database WHERE datdba = seller_role.oid)
       OR EXISTS (SELECT 1 FROM pg_namespace WHERE nspowner = seller_role.oid)
       OR EXISTS (SELECT 1 FROM pg_class WHERE relowner = seller_role.oid) THEN
        RAISE EXCEPTION 'Satıcı rolü başka role üye veya nesne sahibi olamaz: %', seller_name;
    END IF;
    IF coalesce(seller_role.rolconfig, ARRAY[]::text[])
       @> ARRAY['default_transaction_read_only=on'] THEN
        RAISE EXCEPTION 'Satıcı rolü default_transaction_read_only=on olamaz: %', seller_name;
    END IF;

    EXECUTE format('GRANT CONNECT ON DATABASE %I TO %I', database_name, seller_name);
    EXECUTE format('GRANT USAGE ON SCHEMA public TO %I', seller_name);
    FOREACH object_name IN ARRAY read_relations LOOP
        EXECUTE format('GRANT SELECT ON TABLE public.%I TO %I', object_name, seller_name);
    END LOOP;
    -- Satıcı portföyü soft delete kullanır; bu dört tabloda hard DELETE verilmez.
    FOREACH object_name IN ARRAY upsert_tables LOOP
        EXECUTE format(
            'GRANT SELECT, INSERT, UPDATE ON TABLE public.%I TO %I',
            object_name,
            seller_name
        );
    END LOOP;
    -- Süresi dolmuş idempotency kayıtlarının temizliği için yalnız bu tabloda DELETE verilir.
    EXECUTE format(
        'GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.idempotency_keys TO %I',
        seller_name
    );
    FOREACH object_name IN ARRAY identity_sequences LOOP
        EXECUTE format(
            'GRANT USAGE, SELECT ON SEQUENCE public.%I TO %I',
            object_name,
            seller_name
        );
    END LOOP;

    IF has_database_privilege(seller_name, database_name, 'CREATE')
       OR has_schema_privilege(seller_name, 'public', 'CREATE')
       OR EXISTS (
           SELECT 1 FROM pg_class AS c
           JOIN pg_namespace AS n ON n.oid = c.relnamespace
           WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p', 'v', 'm', 'f')
           AND (
               has_table_privilege(seller_name, c.oid, 'TRUNCATE,REFERENCES,TRIGGER')
               OR (
                   NOT (c.relname = ANY(all_seller_tables))
                   AND (
                       has_table_privilege(seller_name, c.oid, 'INSERT,UPDATE,DELETE')
                       OR has_any_column_privilege(seller_name, c.oid, 'INSERT,UPDATE,REFERENCES')
                   )
               )
               OR (
                   c.relname = ANY(upsert_tables)
                   AND has_table_privilege(seller_name, c.oid, 'DELETE')
               )
           )
       ) THEN
        RAISE EXCEPTION 'Satıcı rolünde izin sınırını aşan yetki var: %', seller_name;
    END IF;

    RAISE NOTICE 'Satıcı rolü hazır: % / %. Şifreyi psql içindeki \password ile belirleyin.',
        seller_name, database_name;
END
$setup$;

COMMIT;
