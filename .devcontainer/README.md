# Dev Container Setup for Cruddur

This directory contains the Dev Container configuration for the Cruddur AWS Cloud Project Bootcamp.

## What's Included

- **Python 3.10** with development tools (black, flake8, pytest, debugpy)
- **VS Code Extensions** pre-configured for Python development
- **All Services** from the main docker-compose (Flask, React, DynamoDB, PostgreSQL, X-Ray)
- **Port Forwarding** for all services (4567, 3000, 8000, 5432, 2000)

## Getting Started

### Prerequisites
- VS Code with the [Dev Containers extension](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-containers)
- Docker Desktop installed and running

### Usage

1. **Open in Dev Container**
   ```bash
   # Clone and open the project in VS Code
   code aws-bootcamp-cruddur-2023
   ```

2. **Reopen in Container**
   - When VS Code opens, press `Ctrl+Shift+P` (or `Cmd+Shift+P` on Mac)
   - Select "Dev Containers: Reopen in Container"
   - VS Code will build and start the Dev Container

3. **Start Services**
   Once in the Dev Container, start the services:
   ```bash
   # Start all services
   docker-compose up -d
   
   # Or start individual services
   docker-compose up -d backend-flask dynamodb-local postgres xray-daemon
   ```

4. **Access Services**
   - Backend Flask: http://localhost:4567
   - Frontend React: http://localhost:3000
   - DynamoDB Local: http://localhost:8000
   - PostgreSQL: localhost:5432
   - AWS X-Ray: localhost:2000

## Development Workflow

### Backend Development
```bash
# Navigate to backend directory
cd backend-flask

# Run the Flask app
python app.py

# Run tests
pytest

# Format code
black .

# Lint code
flake8 .
```

### Frontend Development
```bash
# Navigate to frontend directory
cd frontend-react-js

# Install dependencies
npm install

# Start development server
npm start
```

## Features

### VS Code Extensions
- Python language support
- Black formatter
- Flake8 linter
- Docker support
- Debugging support
- JSON and YAML support

### Environment Variables
All environment variables from `backend-flask/.env` are automatically loaded.

### Port Forwarding
All service ports are automatically forwarded to your local machine for easy access.

### Volume Mounting
- Project code is mounted at `/workspace`
- Changes are automatically synced between your host and container
- Python virtual environment is excluded for performance

## Troubleshooting

### Container Won't Start
- Ensure Docker Desktop is running
- Check for port conflicts on your local machine
- Rebuild the container: `Dev Containers: Rebuild Container` from VS Code command palette

### Services Not Accessible
- Check if services are running: `docker-compose ps`
- View logs: `docker-compose logs [service-name]`
- Restart services: `docker-compose restart [service-name]`

### Python Issues
- Install dependencies: `pip install -r backend-flask/requirements.txt`
- Check Python path: `which python`
- Verify virtual environment: `echo $VIRTUAL_ENV`

## Benefits of Dev Containers

1. **Consistent Environment**: Same development environment across all machines
2. **Zero Setup**: No need to install Python, Node.js, or other dependencies locally
3. **Isolated Development**: Keeps your host machine clean
4. **Team Collaboration**: Everyone works with the same tools and versions
5. **Easy Onboarding**: New team members can start coding in minutes
