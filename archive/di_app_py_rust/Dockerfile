# Stage: Generate Base Image ---------------------
# Comment this out after base image is generated
# and saved to docker hub.

# FROM rust:1.87.0-bookworm

# RUN apt-get update && apt-get install -y \
#     python3 python3-pip \
#     patchelf && \
#     rm -rf /var/lib/apt/lists/*

# RUN cargo install maturin

# # -----------------------------------------------

# Stage 1: Build
FROM ghcr.io/kpmg-us/rust-maturin-base:latest AS builder


# Copy your project files
COPY ./Backend/clara_ai_sdk_di_processor /app/clara_ai_sdk_di_processor

WORKDIR /app/clara_ai_sdk_di_processor

# Build the Rust extension
RUN maturin build --release

# Stage 2: Runtime
FROM python:3.11-slim-bookworm

COPY ./Backend/di_app_py_rust /app/di_app_py_rust

# Copy the built wheel from the builder stage
COPY --from=builder /app/clara_ai_sdk_di_processor/target/wheels/*.whl /app/di_app_py_rust

WORKDIR /app/di_app_py_rust

ENV UV_PROJECT_ENVIRONMENT /usr/local

RUN pip install uv && \
    uv sync && \
    uv pip install --system *.whl

# Command to run your Python application
CMD ["python", "main.py"]