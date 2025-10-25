#!/bin/bash

# YoMa Toons Automation Platform Setup Script

echo "🚀 Setting up YoMa Toons Automation Platform..."

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "📝 Creating .env file from template..."
    cp env.example .env
    echo "⚠️  Please edit .env file with your API keys and credentials before continuing."
    echo "   Required: OPENAI_API_KEY, GOOGLE_SERVICE_ACCOUNT_JSON, GOOGLE_DRIVE_BASE_FOLDER_ID"
    echo "   Optional: METRICOOL_API_KEY"
    read -p "Press Enter to continue after editing .env file..."
fi

# Create necessary directories
echo "📁 Creating necessary directories..."
mkdir -p uploads
mkdir -p resources
mkdir -p backend/app/alembic/versions

# Set permissions
chmod 755 uploads
chmod 755 resources

# Build and start services
echo "🔨 Building and starting services..."
docker-compose up --build -d

# Wait for services to be ready
echo "⏳ Waiting for services to be ready..."
sleep 30

# Check if services are running
echo "🔍 Checking service health..."

# Check PostgreSQL
if docker-compose exec -T postgres pg_isready -U user -d yomatoons > /dev/null 2>&1; then
    echo "✅ PostgreSQL is ready"
else
    echo "❌ PostgreSQL is not ready"
fi

# Check Redis
if docker-compose exec -T redis redis-cli ping > /dev/null 2>&1; then
    echo "✅ Redis is ready"
else
    echo "❌ Redis is not ready"
fi

# Check Backend
if curl -f http://localhost:8000/health > /dev/null 2>&1; then
    echo "✅ Backend API is ready"
else
    echo "❌ Backend API is not ready"
fi

# Check Frontend
if curl -f http://localhost:3000 > /dev/null 2>&1; then
    echo "✅ Frontend is ready"
else
    echo "❌ Frontend is not ready"
fi

# Create initial data
echo "🌱 Creating initial data..."
docker-compose exec -T backend python -c "
from backend.app.seed import create_initial_data
create_initial_data()
"

echo ""
echo "🎉 Setup complete!"
echo ""
echo "📱 Access your applications:"
echo "   Frontend: http://localhost:3000"
echo "   Backend API: http://localhost:8000"
echo "   API Documentation: http://localhost:8000/docs"
echo ""
echo "👤 Default users created:"
echo "   Superadmin: admin@yomatoons.com / admin123"
echo "   Admin: admin@example.com / admin123"
echo "   User: user@example.com / user123"
echo ""
echo "📋 Next steps:"
echo "   1. Login to the frontend with admin credentials"
echo "   2. Upload your first video files"
echo "   3. Monitor processing in the dashboard"
echo "   4. Check admin panel for system statistics"
echo ""
echo "🔧 Useful commands:"
echo "   View logs: docker-compose logs"
echo "   Stop services: docker-compose down"
echo "   Restart services: docker-compose restart"
echo "   Update services: docker-compose up --build -d"
echo ""
echo "📚 For more information, see README.md"
