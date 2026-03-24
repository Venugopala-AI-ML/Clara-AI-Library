FROM python:3.11-slim-bullseye


# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    apt-transport-https \
    lsb-release \
    gnupg \
    && rm -rf /var/lib/apt/lists/*

# Install Azure CLI
RUN curl -sL https://aka.ms/InstallAzureCLIDeb | bash

# Create a non-root user
RUN useradd --create-home appuser && \
    mkdir -p /app && \
    chown -R appuser:appuser /app
    
# Install uv (Python dependency manager)
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

# Copy the entire agents/ folder into the container
COPY ./clara_api_server/packages/ /app

# Set working directory to the folder where pyproject.toml is
WORKDIR /app/clara_ai_agents_app

# Install dependencies using uv
RUN uv sync --frozen --no-cache

# Move to project root so agents is a proper module
WORKDIR /app

# Validate that main.py is syntactically correct without running it
# RUN /app/clara_ai_agents_app/.venv/bin/python -m py_compile /app/clara_ai_agents_app/main.py

# Set environment variables
ENV PORT=5000
ENV SSH_PORT=2222

# Expose necessary ports
EXPOSE 5000 2222

# Switch to non-root user
USER appuser

# Run the FastAPI app using uvicorn from the .venv
CMD ["/app/clara_ai_agents_app/.venv/bin/python", "clara_ai_agents_app/agents_apis/main.py"]
