"""PostgreSQL bağlantısı. Adres ortam değişkeninden okunur, şifre pgpass.conf'tadır."""

import os

import psycopg

DATABASE_URL_ENV = "DATABASE_URL"
API_DATABASE_URL_ENV = "API_DATABASE_URL"
SELLER_DATABASE_URL_ENV = "SELLER_DATABASE_URL"

_EXAMPLE_USERS = {
    API_DATABASE_URL_ENV: "fiyat_takip_api",
    SELLER_DATABASE_URL_ENV: "fiyat_takip_seller",
}


def database_url(env: str = DATABASE_URL_ENV) -> str:
    """Yazan, okuma (`API_DATABASE_URL`) veya satıcı (`SELLER_DATABASE_URL`) adresi."""
    url = os.getenv(env, "").strip()
    if not url:
        user = _EXAMPLE_USERS.get(env, "fiyat_takip")
        raise RuntimeError(
            f"{env} tanımlı değil (ör. "
            f"postgresql://{user}@localhost:5432/fiyat_takip)"
        )
    return url


def connect(url: str) -> psycopg.Connection:
    """Oturum saati UTC olan bağlantı.

    Her komut kendi başına kalıcı olur (autocommit); birlikte kalıcı olması
    gereken komutlar çağıran tarafta `with conn.transaction():` içinde çalışır.
    Süre sınırları: sunucuya bağlanma 10 sn; bir tablo kilidini bekleme 30 sn
    (ör. pgAdmin'de yarım bırakılmış bir işlem zamanlanmış turu sonsuza kadar
    bekletmesin, hata versin).
    """
    return psycopg.connect(
        url,
        autocommit=True,
        application_name="fiyat_takip",
        connect_timeout=10,
        keepalives=1,
        keepalives_idle=60,
        keepalives_interval=10,
        keepalives_count=5,
        options="-c TimeZone=UTC -c lock_timeout=30s",
    )
