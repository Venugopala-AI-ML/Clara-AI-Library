FROM python:3.11-slim-bullseye

# Install necessary build dependencies and ODBC driver
RUN apt-get update && \
    apt-get install -y --no-install-recommends curl gnupg2 && \
    curl https://packages.microsoft.com/keys/microsoft.asc | tee /etc/apt/trusted.gpg.d/microsoft.asc && \
    curl https://packages.microsoft.com/config/debian/11/prod.list | tee /etc/apt/sources.list.d/mssql-release.list && \
    apt-get update && \
    ACCEPT_EULA=Y apt-get install -y msodbcsql17 && \
    apt-get autoremove -y && \
    apt-get clean && \
    apt-get install -y procps && \
    rm -rf /var/lib/apt/lists/* /tmp/* /var/tmp/*


# Copy the app files and install Python dependencies
COPY ./build/wheels/*.whl /app/files/

# Set working directory
WORKDIR /app/files

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir ./clara_ai_sdk*.whl ./clara_ai_rag_app*.whl && \
    pip install --no-cache-dir memray && \
    pip freeze

# Set tiktoken cache
RUN mkdir /opt/tiktoken
COPY ./tiktoken_cache /opt/tiktoken
ENV TIKTOKEN_CACHE_DIR=/opt/tiktoken

# Set environment variables
ENV PORT 5000
ENV SSH_PORT 2222

# Expose necessary ports
EXPOSE 5000 8265 2222

# Command to run the application
CMD ["kpmg-rag-engine"]
