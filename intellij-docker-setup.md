# IntelliJ Docker Development Setup for Cruddur

This guide shows how to set up Docker-based development for IntelliJ IDEA with the Cruddur project.

## 🚀 Quick Start

### 1. Start Development Services
```bash
# Start all services in development mode
docker-compose -f docker-compose.dev.yaml up -d

# View logs
docker-compose -f docker-compose.dev.yaml logs -f backend-flask
```

### 2. Configure IntelliJ for Docker Development

#### Method 1: Docker Interpreter (Recommended)
1. **IntelliJ IDEA → File → Settings → Project → Python Interpreter**
2. **Click ⚙️ → Add Docker Interpreter**
3. **Configure:**
   - Docker Server: Docker Desktop
   - Image name: `aws-bootcamp-cruddur-2023_backend-flask`
   - Python interpreter path: `/usr/local/bin/python3`

#### Method 2: Remote Debugging
1. **Add debugpy to requirements.txt:**
   ```
   debugpy==1.6.0
   ```

2. **Update app.py for debugging:**
   ```python
   if __name__ == "__main__":
       import debugpy
       debugpy.listen(('0.0.0.0', 5678))
       debugpy.wait_for_client()  # Wait for debugger to attach
       
       port = int(os.environ.get('PORT', 4567))
       app.run(debug=False, host='0.0.0.0', port=port)
   ```

3. **Create Docker Run Configuration:**
   - **Run → Edit Configurations → + → Docker**
   - **Name:** Backend Flask Debug
   - **Server:** Docker
   - **Image:** aws-bootcamp-cruddur-2023_backend-flask
   - **Port bindings:** 4567:4567, 5678:5678

4. **Create Python Debug Configuration:**
   - **Run → Edit Configurations → + → Python Debug Server**
   - **Name:** Flask Remote Debug
   - **Host:** localhost
   - **Port:** 5678

### 3. Development Workflow

#### Running the Application
```bash
# Start services
docker-compose -f docker-compose.dev.yaml up -d

# Restart backend with code changes
docker-compose -f docker-compose.dev.yaml restart backend-flask

# Access services
# Backend: http://localhost:4567
# Frontend: http://localhost:3000
# DynamoDB: http://localhost:8000
```

#### Code Changes
- **Local files** are automatically synced to the container via volumes
- **Changes are hot-reloaded** for Flask (with FLASK_DEBUG=1)
- **Restart container** if you change dependencies

#### Testing
```bash
# Run tests inside container
docker-compose -f docker-compose.dev.yaml exec backend-flask pytest

# Run with coverage
docker-compose -f docker-compose.dev.yaml exec backend-flask pytest --cov=.

# Lint code
docker-compose -f docker-compose.dev.yaml exec backend-flask flake8 .
```

## 🔧 IntelliJ Configuration Details

### Docker Integration Setup
1. **File → Settings → Build, Execution, Deployment → Docker**
2. **Click + → Docker**
3. **Name:** Docker Desktop
4. **Connect to Docker daemon:** Unix socket (/var/run/docker.sock)

### Python Interpreter Setup
1. **File → Settings → Project → Python Interpreter**
2. **⚙️ → Add → Docker**
3. **Select Docker configuration**
4. **Image name:** `aws-bootcamp-cruddur-2023_backend-flask`
5. **Python interpreter path:** `/usr/local/bin/python3`

### Run/Debug Configurations

#### Flask Run Configuration
```
Name: Flask Backend
Type: Python
Module name: flask
Parameters: run --host=0.0.0.0 --port=4567
Environment variables:
  FLASK_ENV=development
  FLASK_DEBUG=1
  PYTHONPATH=/backend-flask
Working directory: /backend-flask
Python interpreter: Docker interpreter
```

#### Test Configuration
```
Name: pytest
Type: pytest
Target: /backend-flask
Python interpreter: Docker interpreter
```

## 📁 Project Structure
```
aws-bootcamp-cruddur-2023/
├── docker-compose.dev.yaml     # Development services
├── backend-flask/
│   ├── Dockerfile.dev         # Development image
│   ├── app.py                 # Flask application
│   ├── requirements.txt       # Python dependencies
│   └── .env                   # Environment variables
├── frontend-react-js/         # React frontend
└── docker/                    # Docker data volumes
```

## 🛠️ Useful Commands

### Container Management
```bash
# Build development image
docker-compose -f docker-compose.dev.yaml build backend-flask

# Start specific service
docker-compose -f docker-compose.dev.yaml up -d backend-flask

# Stop all services
docker-compose -f docker-compose.dev.yaml down

# View logs
docker-compose -f docker-compose.dev.yaml logs -f [service-name]

# Execute commands in container
docker-compose -f docker-compose.dev.yaml exec backend-flask bash
```

### Development Tools
```bash
# Format code
docker-compose -f docker-compose.dev.yaml exec backend-flask black .

# Lint code
docker-compose -f docker-compose.dev.yaml exec backend-flask flake8 .

# Install new packages
docker-compose -f docker-compose.dev.yaml exec backend-flask pip install package-name

# Update requirements.txt
docker-compose -f docker-compose.dev.yaml exec backend-flask pip freeze > requirements.txt
```

## 🎯 Benefits of This Setup

1. **Consistent Environment:** Same Docker container for all team members
2. **IntelliJ Integration:** Full IDE support with Docker interpreter
3. **Hot Reloading:** Code changes are immediately reflected
4. **Isolated Dependencies:** No need to install Python/Node locally
5. **Easy Debugging:** Remote debugging support
6. **Full Stack:** All services (Flask, React, DBs) running together

## 🔍 Troubleshooting

### Port Conflicts
If ports are already in use:
```bash
# Check what's using ports
lsof -i :4567
lsof -i :3000

# Kill processes
kill -9 <PID>
```

### Container Issues
```bash
# Rebuild container
docker-compose -f docker-compose.dev.yaml build --no-cache backend-flask

# Remove all containers
docker-compose -f docker-compose.dev.yaml down -v
```

### IntelliJ Connection Issues
1. **Ensure Docker Desktop is running**
2. **Check Docker plugin is enabled in IntelliJ**
3. **Verify Docker daemon connection in Settings**
4. **Rebuild Docker image after dependency changes**
