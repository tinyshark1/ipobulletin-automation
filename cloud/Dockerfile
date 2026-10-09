# Publishing guarantee, layer L3: the same Python pipeline as publish.yml, run by Cloud Run (cloud/run_job.py).
# Built from the repository root by .github/workflows/cloud-image.yml on every merge into main:
#   docker build -f cloud/Dockerfile -t <region>-docker.pkg.dev/<project>/ipob/publisher:<sha> .
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt \
 && pip install --no-deps "https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl"
COPY . .
RUN useradd --create-home ipob && chown -R ipob /app
USER ipob
CMD ["python", "-m", "cloud.run_job"]
