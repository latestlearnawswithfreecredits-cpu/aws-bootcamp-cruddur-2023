FROM python:3.10-slim-buster

# Install system dependencies
RUN apt-get update && apt-get install -y \
    git \
    curl \
    vim \
    nodejs \
    npm \
    && rm -rf /var/lib/apt/lists/*

# Install Python development tools
RUN pip install --upgrade pip
RUN pip install \
    black \
    flake8 \
    pytest \
    pytest-cov \
    debugpy

# Set working directory
WORKDIR /workspace

# Create non-root user (optional, but good practice)
RUN useradd -m -s /bin/bash vscode && \
    chown -R vscode:vscode /workspace
USER vscode
