# How to Run the Student API Application on Windows CMD

## Prerequisites
- Python 3.7+ installed
- PostgreSQL database accessible at 10.0.0.24:5433
- Virtual environment (.venv) already created

## Step-by-Step Instructions

### 1. Open Command Prompt (CMD)
- Press `Win + R`, type `cmd`, and press Enter
- Navigate to your project directory:
```cmd
cd C:\Users\Greenmile\PycharmProjects\students_api
```

### 2. Activate Virtual Environment
```cmd
.venv\Scripts\activate.bat
```

```powershell
# Or use PowerShell
.venv\Scripts\Activate.ps1
```

You should see `(.venv)` prefix in your command prompt after activation.

### 3. Install Dependencies (if needed)
If you haven't installed dependencies yet:
```cmd
pip install fastapi uvicorn sqlalchemy psycopg2-binary
```

### 4. Run the Application
You have two options:

#### Option A: Using FastAPI CLI (Recommended)
```cmd
fastapi dev main.py
```

#### Option B: Using Uvicorn directly
```cmd
uvicorn main:app --reload
```

## Access the Application
Once running, you can access:
- **API Documentation**: http://localhost:8000/docs
- **Alternative Docs**: http://localhost:8000/redoc
- **API Base URL**: http://localhost:8000

## Available Endpoints
- `/student/*` - Student operations
- `/academic/*` - Academic operations  
- `/testing/*` - Application testing routes

## Troubleshooting
- If you get database connection errors, ensure PostgreSQL is accessible at the configured IP
- If port 8000 is in use, the app will automatically use the next available port (8001, 8002, etc.)
- To stop the server, press `Ctrl + C` in the terminal

## Database Configuration
The application connects to PostgreSQL with these settings:
- Host: 10.0.0.24
- Port: 5433
- Database: zvidzidzo
- Schema: aris (fallback to public)
