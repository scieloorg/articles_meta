FROM python:3.12-alpine AS base
RUN apk upgrade --no-cache

FROM base AS build
RUN apk add --no-cache build-base git
WORKDIR /src
COPY requirements.txt .
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
RUN pip install --no-cache-dir --only-binary=lxml -r requirements.txt gunicorn
COPY setup.py setup.cfg MANIFEST.in README.md CHANGES.txt ./
COPY articlemeta articlemeta
COPY processing processing
RUN pip install --no-cache-dir --no-deps . && pip check && pip uninstall -y pip

FROM base
LABEL maintainer="tecnologia@scielo.org"
# Both pip and ensurepip's bundled wheel vendor pkg_resources from setuptools.
RUN python -m pip uninstall -y pip \
    && rm -rf /usr/local/lib/python3.12/ensurepip
COPY --from=build /opt/venv /opt/venv
COPY production.ini-TEMPLATE /app/config.ini
WORKDIR /app
ENV PATH="/opt/venv/bin:$PATH" \
    ARTICLEMETA_SETTINGS_FILE=/app/config.ini \
    PYTHONUNBUFFERED=1
USER nobody
RUN python -c "from articlemeta.thrift.server import Dispatcher; import gunicorn" \
    && test -z "$(find /usr/local/lib /opt/venv -name pip -o -name ensurepip \
        -o -name setuptools -o -name pkg_resources -o -name 'pip-*.whl')"
