FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip install --no-cache-dir .
ENV YOKE_JWT_SECRET=dev-only-change-me-please-32chars!!
EXPOSE 8080
CMD ["yoke", "serve", "--host", "0.0.0.0", "--port", "8080"]
