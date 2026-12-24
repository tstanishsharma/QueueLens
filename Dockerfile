FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml ./
COPY src ./src
RUN --mount=type=secret,id=build_ca if [ -f /run/secrets/build_ca ]; then export PIP_CERT=/run/secrets/build_ca; fi; python -m pip install --no-cache-dir . && useradd --create-home queuelens && mkdir /data && chown queuelens:queuelens /data
USER queuelens
ENV QUEUELENS_DB=/data/queuelens.sqlite3
VOLUME ["/data"]
EXPOSE 8000
CMD ["python", "-m", "queuelens.launch", "--host", "0.0.0.0", "--database", "/data/queuelens.sqlite3"]
