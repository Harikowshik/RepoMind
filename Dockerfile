FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/* && useradd -m explorer
WORKDIR /app
COPY requirements-hybrid.txt .
RUN pip install --no-cache-dir -r requirements-hybrid.txt
COPY repomind/ repomind/
COPY demo/ demo/
USER explorer
ENV REPOMIND_CONTAINER=1 PYTHONDONTWRITEBYTECODE=1
EXPOSE 8765
ENTRYPOINT ["python", "-m", "repomind"]
CMD ["demo", "--hybrid"]
