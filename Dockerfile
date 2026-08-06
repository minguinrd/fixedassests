FROM node:20-slim AS build-stage
WORKDIR /app-build
COPY package.json postcss.config.js tailwind.config.js ./
RUN npm install
COPY app/static/css/input.css ./app/static/css/input.css
COPY app/templates ./app/templates
RUN npm run build

FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libcairo2 \
    libpango-1.0-0 \
    libpangocairo-1.0-0 \
    libgdk-pixbuf-xlib-2.0-0 \
    libffi-dev \
    shared-mime-info \
    fonts-dejavu-core \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
COPY --from=build-stage /app-build/app/static/css/output.css ./app/static/css/output.css

RUN mkdir -p /app/instance

EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:5000/ || exit 1

CMD ["sh", "-c", "python seed.py && gunicorn -w 4 -b 0.0.0.0:5000 'app:create_app()'"]
