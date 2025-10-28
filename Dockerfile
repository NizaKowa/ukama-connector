# Start with a small, secure base image
FROM python:3.11-slim

# Set working directory inside the container
WORKDIR /app

# Copy requirements file and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the Python script and the security certificates
COPY ukama_connector.py .
# Copy the entire certs folder. This MUST be secure on the client machine.
COPY certs/ ./certs/ 

# Command to run the application when the container starts
CMD ["python", "ukama_connector.py"]