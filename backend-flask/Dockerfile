# Use the official Python image from the Docker Hub
FROM python:3.10-slim-buster

# Set the working directory in the container
WORKDIR /backend-flask

# Install any needed packages specified in requirements.txt
COPY requirements.txt requirements.txt

# Install corporate CA certificates for SSL verification behind proxy
COPY corporate-ca.crt /tmp/corporate-ca.crt
RUN cat /tmp/corporate-ca.crt >> /etc/ssl/certs/ca-certificates.crt
ENV REQUESTS_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt
ENV PIP_CERT=/etc/ssl/certs/ca-certificates.crt
ENV SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt

# Install pip packages
RUN pip3 install -r requirements.txt

# Copy the .env file into the container
COPY .env .env

# Copy the current directory contents into the container at /backend-flask
# This includes all application code and files
# except those specified in .dockerignore
# . means the current directory on the host machine (/backend-flask)
# . means the current directory in the container (/backend-flask)
COPY . .

# Expose port 4567 for the Flask app
EXPOSE 4567

# Define the command to run the Flask app
CMD ["python3", "app.py"]
