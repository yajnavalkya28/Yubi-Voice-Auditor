FROM python:3.12.7-slim-bookworm
WORKDIR /app
COPY src ./src
COPY tests ./tests
ENV PYTHONPATH=/app/src PYTHONUNBUFFERED=1
CMD ["sh", "-c", "python -m unittest tests.test_invariants && python -m voiceaudit demo"]
