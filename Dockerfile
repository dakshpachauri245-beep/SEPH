# Use official Python runtime as a parent image
FROM python:3.10-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000

# Set working directory
WORKDIR /app

# Install system dependencies
# gcc and python3-dev are often needed for compiling Python packages (like torch/numpy)
RUN apt-get update && apt-get install -y \
    gcc \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first to leverage Docker cache
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# If you decide to use Playwright in the future, uncomment these lines:
# RUN playwright install --with-deps chromium

# Copy the rest of the application
COPY . .

# Create a non-root user for security (Koyeb/best practices)
RUN adduser --disabled-password --gecos '' appuser && chown -R appuser:appuser /app
USER appuser

# Expose the port
EXPOSE 8000

# Run the application using gunicorn
# Workers: 1-2 is usually enough for this size, adjusting timeout for ML loading
CMD gunicorn --bind 0.0.0.0:$PORT --workers 1 --threads 8 --timeout 120 index:app
