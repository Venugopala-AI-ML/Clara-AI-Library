# Stage 1: Build
FROM rust:1.87.0-bookworm AS builder


# Copy your project files
COPY ./Backend/actix_web_app /app/files/actix_web_app

WORKDIR /app/files/actix_web_app

RUN cargo build --release

# Stage 2: Runtime
FROM debian:bookworm-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        openssl \
        libssl3 \
    && rm -rf /var/lib/apt/lists/*
    
WORKDIR /app

COPY --from=builder /app/files/actix_web_app/target/release/di_processor .

# Expose the port your app runs on
ENV PORT 5000
ENV SSH_PORT 2222

# Expose necessary ports
EXPOSE 5000 8265 2222

# Command to run your Python application
CMD ["./di_processor"]