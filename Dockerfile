FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Create necessary directories
RUN mkdir -p uploads logs

# Run as non-root user
RUN useradd -m -u 1000 worldos && chown -R worldos:worldos /app
USER worldos

EXPOSE 5000

CMD ["python", "app.py"]
