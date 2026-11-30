FROM python:3.10-slim
WORKDIR /app
COPY index.html .
RUN chown -R 1000:1000 /app
USER 1000:1000
ENV VITE_API_BASE_URL=http://localhost:8000
EXPOSE 8080
CMD ["sh", "-c", "echo \"window.API_BASE_URL='${VITE_API_BASE_URL}'\" > config.js && exec python -m http.server 8080"]
