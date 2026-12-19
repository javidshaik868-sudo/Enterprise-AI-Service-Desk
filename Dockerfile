FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN addgroup --system app && adduser --system --ingroup app app
COPY --chown=app:app frontend ./frontend
COPY --chown=app:app backend ./backend
COPY --chown=app:app ai_engine ./ai_engine
COPY --chown=app:app database ./database

EXPOSE 8000
USER app
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
