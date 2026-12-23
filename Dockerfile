FROM node:24-bookworm-slim AS web
WORKDIR /work
COPY package*.json tsconfig.json ./
RUN npm ci
COPY frontend frontend
RUN npm run build

FROM python:3.13-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 REPORT_FONT=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf
RUN apt-get update && apt-get install -y --no-install-recommends fonts-dejavu-core libgomp1 && rm -rf /var/lib/apt/lists/* && useradd --system --create-home faculty
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend backend
COPY datasets/demo/blank_marks_template.xlsx datasets/demo/blank_marks_template.xlsx
COPY --from=web /work/frontend/dist frontend/dist
USER faculty
EXPOSE 8000
CMD ["uvicorn","backend.main:app","--host","0.0.0.0","--port","8000","--no-access-log"]
