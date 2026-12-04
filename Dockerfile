# 1. aşama: web arayüzü yalnız burada derlenir; Node.js son imaja girmez.
FROM node:26.14.0-bookworm-slim@sha256:c54438ba7af5c051f986abcbd084d07111a0c442343f3c27941806a4dddcb57c AS web-builder
WORKDIR /src/web
COPY web/package.json web/package-lock.json web/.npmrc ./
RUN npm ci --ignore-scripts --no-audit --no-fund
COPY web/ ./
RUN npm run build

# 2. aşama: imajdaki kod parmak izi, kaynak bilgisayardaki Export ile aynı
# betikle ve aynı dosyalardan hesaplanır.
FROM python:3.13.15-slim-bookworm@sha256:2325bb286ec344af3e5898cc224b5844e2707ac6e26b1632516fd3edc84a5e26 AS web-fingerprint
COPY app/delivery/web_source.py /opt/web_source.py
COPY web/ /src/web/
RUN python /opt/web_source.py /src/web > /opt/web_source.sha256

# 3. aşama: teslim imajı.
FROM python:3.13.15-slim-bookworm@sha256:2325bb286ec344af3e5898cc224b5844e2707ac6e26b1632516fd3edc84a5e26

LABEL org.opencontainers.image.title="fiyat-takip-teslim" \
      org.opencontainers.image.description="Salt okunur telefon fiyat takip ve indirim tahmini teslim imajı" \
      org.opencontainers.image.source="https://github.com/Emir-Ars/Urun-indirim-takip"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    HOME=/tmp

# LightGBM'nin sabit Linux wheel'i OpenMP kitaplığına ihtiyaç duyar.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1=12.2.0-14+deb12u1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements-linux.lock /opt/requirements-linux.lock
RUN python -m pip install --no-cache-dir --no-compile --only-binary=:all: \
        --require-hashes -r /opt/requirements-linux.lock \
    && python -m pip check

RUN groupadd --gid 10001 app \
    && useradd --uid 10001 --gid 10001 --no-create-home app \
    && mkdir -p /app/config /app/data/ml/golge \
    && chown -R 10001:10001 /app

WORKDIR /app
COPY requirements-linux.lock requirements-linux.lock
COPY --chown=10001:10001 app/ app/
COPY --chown=10001:10001 .streamlit/ .streamlit/
COPY --chown=10001:10001 tools/docker_entrypoint.py tools/docker_entrypoint.py
COPY scripts/api_okuma_rolu.sql scripts/api_okuma_rolu.sql
# Ön kayıt yalnız uyumluluk doğrulaması içindir; çalışma ayarları paketten gelir.
COPY config/shadow.json /opt/delivery/shadow.json
COPY --from=web-fingerprint /opt/web_source.sha256 /opt/delivery/web_source.sha256
COPY --from=web-builder --chown=10001:10001 /src/web/dist /app/web_dist

USER 10001:10001
ENTRYPOINT ["python", "/app/tools/docker_entrypoint.py"]
CMD ["python", "--version"]
