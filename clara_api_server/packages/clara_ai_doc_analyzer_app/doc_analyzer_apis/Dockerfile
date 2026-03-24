FROM python:3.11-alpine as python-build

# Copy the app files and install Python dependencies
COPY ./clara_api_server /app/files/

# Set working directory
WORKDIR /app/files/packages/clara_ai_doc_analyzer_app/doc_analyzer_apis

# Install Python dependencies
RUN pip install pdm && \
        pdm install && \
        pip freeze

FROM python:3.11-alpine as python-build

COPY --from=python-build /app/files/packages/clara_ai_doc_analyzer_app/doc_analyzer_apis /app/doc_analyzer_apis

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
CMD ["pdm", "run", "python", "main.py"]
