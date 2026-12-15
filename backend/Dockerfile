# API : dépendances verrouillées et vérifiées par empreinte, utilisateur non privilégié.
FROM python:3.12-slim-bookworm AS dependances
WORKDIR /app
COPY requirements.lock .
RUN pip install --no-cache-dir --require-hashes --no-deps -r requirements.lock

FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONUTF8=1
RUN useradd --system --uid 10001 --no-create-home api \
 && mkdir /donnees && chown api /donnees
WORKDIR /app
COPY --from=dependances /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=dependances /usr/local/bin/uvicorn /usr/local/bin/alembic /usr/local/bin/
COPY alembic.ini ./
COPY migrations ./migrations
COPY app ./app
USER api
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/api/v1/sante', timeout=4)"]
# Migrations au démarrage (3.8) ; un seul processus : le limiteur de connexions est en mémoire.
# L'API n'est joignable que par Caddy, dont l'adresse réelle du client est reprise.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:create_app --factory --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips='*' --no-server-header --log-config /dev/null"]
