FROM python:3.12-slim

WORKDIR /srv
COPY pyproject.toml /srv/
RUN pip install --no-cache-dir -e .

COPY app /srv/app
COPY mcp_server /srv/mcp_server

EXPOSE 8000
CMD ["uvicorn", "app.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
