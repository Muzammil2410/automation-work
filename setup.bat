@echo off
REM YoMa Toons Automation Platform Setup Script for Windows

echo 🚀 Setting up YoMa Toons Automation Platform...

REM Check if Docker is installed
docker --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Docker is not installed. Please install Docker Desktop first.
    pause
    exit /b 1
)

REM Check if Docker Compose is installed
docker-compose --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Docker Compose is not installed. Please install Docker Compose first.
    pause
    exit /b 1
)

REM Create .env file if it doesn't exist
if not exist .env (
    echo 📝 Creating .env file from template...
    copy env.example .env
    echo ⚠️  Please edit .env file with your API keys and credentials before continuing.
    echo    Required: OPENAI_API_KEY, GOOGLE_SERVICE_ACCOUNT_JSON, GOOGLE_DRIVE_BASE_FOLDER_ID
    echo    Optional: METRICOOL_API_KEY
    pause
)

REM Create necessary directories
echo 📁 Creating necessary directories...
if not exist uploads mkdir uploads
if not exist resources mkdir resources
if not exist backend\app\alembic\versions mkdir backend\app\alembic\versions

REM Build and start services
echo 🔨 Building and starting services...
docker-compose up --build -d

REM Wait for services to be ready
echo ⏳ Waiting for services to be ready...
timeout /t 30 /nobreak >nul

REM Check if services are running
echo 🔍 Checking service health...

REM Check PostgreSQL
docker-compose exec -T postgres pg_isready -U user -d yomatoons >nul 2>&1
if %errorlevel% equ 0 (
    echo ✅ PostgreSQL is ready
) else (
    echo ❌ PostgreSQL is not ready
)

REM Check Redis
docker-compose exec -T redis redis-cli ping >nul 2>&1
if %errorlevel% equ 0 (
    echo ✅ Redis is ready
) else (
    echo ❌ Redis is not ready
)

REM Check Backend
curl -f http://localhost:8000/health >nul 2>&1
if %errorlevel% equ 0 (
    echo ✅ Backend API is ready
) else (
    echo ❌ Backend API is not ready
)

REM Check Frontend
curl -f http://localhost:3000 >nul 2>&1
if %errorlevel% equ 0 (
    echo ✅ Frontend is ready
) else (
    echo ❌ Frontend is not ready
)

REM Create initial data
echo 🌱 Creating initial data...
docker-compose exec -T backend python -c "from backend.app.seed import create_initial_data; create_initial_data()"

echo.
echo 🎉 Setup complete!
echo.
echo 📱 Access your applications:
echo    Frontend: http://localhost:3000
echo    Backend API: http://localhost:8000
echo    API Documentation: http://localhost:8000/docs
echo.
echo 👤 Default users created:
echo    Superadmin: admin@yomatoons.com / admin123
echo    Admin: admin@example.com / admin123
echo    User: user@example.com / user123
echo.
echo 📋 Next steps:
echo    1. Login to the frontend with admin credentials
echo    2. Upload your first video files
echo    3. Monitor processing in the dashboard
echo    4. Check admin panel for system statistics
echo.
echo 🔧 Useful commands:
echo    View logs: docker-compose logs
echo    Stop services: docker-compose down
echo    Restart services: docker-compose restart
echo    Update services: docker-compose up --build -d
echo.
echo 📚 For more information, see README.md
pause
