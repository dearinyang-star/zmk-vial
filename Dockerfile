FROM python:3.12.16-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2 AS source-parser
COPY server/requirements-syntax.txt /requirements-syntax.txt
RUN python -m pip install --no-cache-dir --only-binary=:all: --target /python-packages -r /requirements-syntax.txt

FROM zmkfirmware/zmk-build-arm:stable@sha256:edb1c953438c6f720ddb79c3762f3972013b7fbbaf4fff3592fc869983e7afc5

RUN mkdir -p /data && chown ubuntu:ubuntu /data && python3 -c 'import yaml, ruamel.yaml'
WORKDIR /app
COPY --from=source-parser /python-packages/ /usr/local/lib/python3.12/dist-packages/
COPY server/ /app/server/
COPY web/ /app/web/
RUN chmod -R a+rX /app/server /app/web

ENV HOME=/home/ubuntu PYTHONDONTWRITEBYTECODE=1
USER ubuntu
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s CMD python3 -c 'from urllib.request import urlopen; urlopen("http://127.0.0.1:8080/healthz", timeout=2)'
CMD ["python3", "-u", "/app/server/app.py"]
