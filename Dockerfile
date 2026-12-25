FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml requirements.txt LICENSE README.md ./
COPY src ./src
COPY data ./data
COPY results ./results
COPY assets ./assets
COPY docs ./docs
COPY examples ./examples

RUN pip install --no-cache-dir -r requirements.txt && pip install --no-cache-dir --no-deps -e .

EXPOSE 8000
CMD ["uvicorn", "air_quality_ai.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
