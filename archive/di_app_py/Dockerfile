FROM python:3.11-alpine

COPY ./Backend/di_app_py /app/di_app_py

WORKDIR /app/di_app_py

ENV UV_PROJECT_ENVIRONMENT /usr/local

RUN pip install uv && \
    uv sync

# Command to run your Python application
CMD ["python", "main.py"]