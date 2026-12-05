"""Yapay Docker kopyasının gerçek HTTP, yetki, çevrimdışı ve ML kabulü."""

import argparse
import http.client
import json
import os
import pickle
import re
import shutil
import socket
import stat
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import psycopg

from app.delivery import bundle, display, prepare
from app.ml import shadow_display, shadow_records
from app.ui.api_client import ApiClient, ApiClientError


def delivery_info():
    # ApiClient yalnız ekranın kullandığı uçlara izin verir; teslim ucu bu
    # yüzden compose sağlık kontrolündeki gibi yerel http.client ile okunur.
    connection = http.client.HTTPConnection("127.0.0.1", 8000, timeout=5)
    try:
        connection.request("GET", "/api/v1/delivery")
        response = connection.getresponse()
        assert response.status == 200
        return json.loads(response.read())
    finally:
        connection.close()


def gateway_get(path, headers=None):
    # Tarayıcı yalnız ağ geçidiyle konuşur; kabul de aynı kapıdan girer.
    connection = http.client.HTTPConnection("127.0.0.1", 8501, timeout=10)
    try:
        connection.request("GET", path, headers=headers or {})
        response = connection.getresponse()
        headers = {name.lower(): value for name, value in response.getheaders()}
        return response.status, headers, response.read()
    finally:
        connection.close()


def gateway_json(path):
    status, headers, body = gateway_get(path)
    assert status == 200, (path, status)
    assert headers["content-type"].startswith("application/json")
    return json.loads(body)


def web(product_key):
    status, _, body = gateway_get("/_web/health")
    assert status == 200 and body == b"ok"
    status, headers, page = gateway_get("/")
    assert status == 200
    assert headers["content-type"] == "text/html; charset=utf-8"
    assert headers["cache-control"] == "no-cache"
    policy = headers["content-security-policy"]
    # Tema betiği satır içidir; özeti yoksa tarayıcı onu engeller.
    assert "script-src 'self' 'sha256-" in policy
    assert "frame-ancestors 'none'" in policy
    html = page.decode("utf-8")
    assert '<div id="root"></div>' in html
    assets = re.findall(r'(?:src|href)="(/assets/[^"]+)"', html)
    assert {Path(asset).suffix for asset in assets} >= {".js", ".css"}
    for asset in assets:
        status, headers, body = gateway_get(asset)
        assert status == 200 and body
        assert "immutable" in headers["cache-control"]
        if asset.endswith(".js"):
            assert headers["content-type"] == "text/javascript; charset=utf-8"
    status, headers, body = gateway_get(f"/telefon/{product_key}")
    assert status == 200 and body == page
    status, _, _ = gateway_get("/assets/olmayan-dosya.js")
    assert status == 404
    detail_path = f"/api/v1/products/{product_key}"
    status, headers, body = gateway_get(detail_path)
    assert status == 200
    detail = json.loads(body)
    assert detail["best_offer"]["current_price"] == 5299900
    assert len(detail["history"]) == len(detail["cimri_history"]) == 2
    # Değişmeyen veri tarayıcıya yeniden gönderilmez: ETag ağ geçidinden
    # geçmeli ve koşullu istek 304 almalı.
    assert headers["cache-control"] == "no-cache"
    status, _, body = gateway_get(detail_path, {"If-None-Match": headers["etag"]})
    assert status == 304 and body == b""
    summary = gateway_json("/api/v1/products/summary")
    assert summary["total_count"] == 1
    assert summary["items"][0]["product"]["product_key"] == product_key
    assert summary["items"][0]["best_price"] == 5299900
    overview = gateway_json("/api/v1/overview")
    assert overview["counts"]["total"] == 1
    assert [item["brand"] for item in overview["brands"]] == ["Apple"]
    # Yapay paket tek ürünlüdür; karşılaştırma hata yollarıyla sınanır. Virgüllü
    # sorgu bozulmadan iletilmeli, API hatası önbelleğe alınmadan dönmeli.
    for keys, expected in ((product_key, 422), (f"{product_key},yok_128gb", 404)):
        status, headers, _ = gateway_get(f"/api/v1/compare?keys={keys}")
        assert status == expected, (keys, status)
        assert headers["cache-control"] == "no-store"
    info = gateway_json("/api/v1/delivery")
    # Web rozetinin "Test verisi" uyarısı bu alana dayanır.
    assert info["mode"] == "delivery" and info["verified"] is True
    assert info["database"].endswith("_test")


def runtime():
    assert "API_DATABASE_URL" not in os.environ
    assert "DATABASE_URL" not in os.environ
    assert not Path("/run/secrets").exists()
    with ApiClient() as client:
        client.get_health()
        product = client.list_products()[0]
        data = client.get_product(product.product_key)
        prediction = client.get_prediction(product.product_key)
    assert data.best_offer.current_price == 5299900
    assert len(data.history) == len(data.cimri_history) == 2
    assert prediction.state == "closed" and prediction.forecast is None
    info = delivery_info()
    assert info["mode"] == "delivery" and info["verified"] is True
    assert info["database"].endswith("_test")
    assert len(info["bundle_sha256_short"]) == 12
    web(product.product_key)
    return dict(http=True, web=True, metadata=True, closed=True, delivery=True)


def offline():
    result = runtime()
    try:
        connection = socket.create_connection(("1.1.1.1", 443), timeout=2)
    except OSError:
        pass
    else:
        connection.close()
        raise AssertionError("Kabul ağı dış dünyaya kapalı olmalı.")
    return dict(**result, offline=True)


def reader():
    from tools.docker_entrypoint import prepare_api_passfile

    url = os.environ["API_DATABASE_URL"]
    path = prepare_api_passfile(url, "/run/secrets/api_password")
    try:
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
        with psycopg.connect(url, passfile=str(path), autocommit=True) as conn:
            assert conn.info.dbname.endswith("_test")
            assert conn.execute("SELECT count(*) FROM products").fetchone()[0] == 1
            conn.execute("SET default_transaction_read_only=off")
            try:
                conn.execute("DELETE FROM products WHERE false")
            except psycopg.errors.InsufficientPrivilege:
                pass
            else:
                raise AssertionError("API rolü yazma yetkisi taşıyor.")
    finally:
        path.unlink()
    return dict(select=True, write_denied=True, passfile_0600=True)


def unavailable():
    try:
        with ApiClient() as client:
            client.get_product("apple_iphone_15_128gb")
    except ApiClientError:
        pass
    else:
        raise AssertionError("Kesintide başarılı fiyat beklenmez.")
    # Sayfa açılmaya devam eder; API hatası tarayıcıya önbelleğe alınmayan
    # 502 (API kapalı) veya 503 (veritabanı kapalı) olarak iletilir.
    status, _, _ = gateway_get("/_web/health")
    assert status == 200
    status, headers, _ = gateway_get("/api/v1/products/apple_iphone_15_128gb")
    assert status in (502, 503), status
    assert headers["cache-control"] == "no-store"
    return dict(unavailable=True, gateway_error=status)


def gate():
    from app.contracts import Catalog
    from app.delivery.__main__ import main as delivery_main

    manifest, _ = bundle.verify_bundle("/bundle")
    assert manifest.database.name.endswith("_test")
    original = bundle.ROOT
    root = Path("/tmp/gate_copy")
    for name in ("app", "config", bundle.SHADOW):
        shutil.copytree(original / name, root / name)
    for name in (
        "requirements-linux.lock",
        "scripts/api_okuma_rolu.sql",
        "tools/docker_entrypoint.py",
    ):
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(original / name, target)
    with patch.object(bundle, "ROOT", root), patch.object(shadow_records, "ROOT", root):
        config = shadow_records.load_config(root / "config/shadow.json")
        product = Catalog.model_validate_json(
            (root / "config/catalog.json").read_bytes()
        ).products[0]
        approval = root / bundle.SHADOW / shadow_display.APPROVAL_FILE
        before = {
            name: bundle.sha(root / name)
            for name in manifest.files
            if name != "database.dump"
        }
        args = [
            "shadow-display",
            "--bundle",
            "/bundle",
            "--evaluation",
            "degerlendirme_final",
        ]
        for now, expected in (
            (datetime(2026, 11, 10, 12, tzinfo=timezone.utc), 1),
            (datetime(2027, 1, 5, 12, tzinfo=timezone.utc), 0),
        ):
            with (
                patch.object(display, "utc_now", lambda: now),
                patch.object(shadow_display, "utc_now", lambda: now),
                patch.object(pickle, "load", side_effect=AssertionError("pickle")),
                patch.object(pickle, "loads", side_effect=AssertionError("pickle")),
            ):
                assert delivery_main(args) == expected
                if expected == 1:
                    assert not approval.exists()
                    continue
                assert shadow_display.prediction_for(product, config, now)["state"] == (
                    "available"
                )
                tomorrow = shadow_display.prediction_for(
                    product, config, now + timedelta(days=1)
                )
                assert tomorrow["state"] == "unavailable"
                assert tomorrow["forecast"] is None
                assert (
                    delivery_main(
                        ["shadow-display", "--bundle", "/bundle", "--disable"]
                    )
                    == 0
                )
                assert (
                    shadow_display.prediction_for(product, config, now)["forecast"]
                    is None
                )
                prepare.prepare_target("/bundle", "check")
        assert all(bundle.sha(root / name) == sha for name, sha in before.items())
    assert not (original / bundle.SHADOW / shadow_display.APPROVAL_FILE).exists()
    return dict(
        early_rejected=True, final_gate=True, next_day_hidden=True, disabled=True
    )


def upgraded():
    with ApiClient() as client:
        client.get_health()
        product = client.list_products()[0]
        data = client.get_product(product.product_key)
    assert data.best_offer.current_price == 5099900
    assert len(data.history) == len(data.cimri_history) == 3
    return dict(
        upgraded=True, price=data.best_offer.current_price, runs=len(data.history)
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mode",
        choices=("runtime", "offline", "reader", "unavailable", "gate", "upgraded"),
    )
    args = parser.parse_args()
    print(json.dumps(globals()[args.mode](), ensure_ascii=False))


if __name__ == "__main__":
    main()
