# API, bot va migratsiya uchun bitta image, buyrug'i compose.yaml da.
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /srv

# Kutubxonalar alohida qatlamda: kod o'zgarsa, qayta o'rnatilmaydi.
COPY pyproject.toml .
RUN python -c "import tomllib; print(*tomllib.load(open('pyproject.toml', 'rb'))['project']['dependencies'], sep='\n')" > /tmp/requirements.txt \
    && pip install --no-cache-dir -r /tmp/requirements.txt \
    && rm /tmp/requirements.txt

COPY alembic.ini .
COPY migrations ./migrations
COPY app ./app
COPY bot ./bot

RUN useradd --system --no-create-home shop
USER shop

CMD ["python", "-m", "uvicorn", "app.api.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
