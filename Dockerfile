FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code and data
COPY src/ ./src/
COPY data/incidents.csv ./data/incidents.csv

# Create output directory
RUN mkdir -p data/output

# Default command
CMD ["python", "src/main.py"]
