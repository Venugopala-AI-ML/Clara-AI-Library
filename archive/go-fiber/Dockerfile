# Stage 1: Build
FROM golang:1.24.4-alpine AS builder


# Copy your project files
COPY ./Backend/go-fiber /app/go-fiber

WORKDIR /app/go-fiber

RUN go build

# Stage 2: Runtime
FROM alpine

WORKDIR /app

# Copy the built wheel from the builder stage
COPY --from=builder /app/go-fiber/go-fiber-app .

# Command to run your Python application
CMD ["./go-fiber-app"]