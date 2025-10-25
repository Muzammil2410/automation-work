# YoMa Toons Automation Platform

A complete, production-ready automation platform for generating, rendering, metadata creation, thumbnail making, and uploading kids' videos across multiple platforms (YouTube, TikTok, Instagram, Facebook).

## 🏗️ Architecture

- **Backend**: Python FastAPI with SQLAlchemy
- **Frontend**: React with Vite and Tailwind CSS
- **Database**: PostgreSQL
- **Task Queue**: Celery with Redis
- **Storage**: Google Drive
- **AI**: OpenAI API for metadata generation
- **Scheduling**: Metricool API integration
- **Containerization**: Docker & Docker Compose

## 🚀 Quick Start

### Prerequisites

- Docker and Docker Compose
- OpenAI API key
- Google Drive service account credentials
- Metricool API key (optional)

### Setup

1. **Clone and navigate to the project:**
   ```bash
   cd yomatoons
   ```

2. **Copy environment file:**
   ```bash
   cp env.example .env
   ```

3. **Configure environment variables in `.env`:**
   ```bash
   # Required
   OPENAI_API_KEY=your-openai-api-key-here
   GOOGLE_SERVICE_ACCOUNT_JSON={"type":"service_account",...}
   GOOGLE_DRIVE_BASE_FOLDER_ID=your-google-drive-folder-id
   
   # Optional
   METRICOOL_API_KEY=your-metricool-api-key-here
   ```

4. **Start the platform:**
   ```bash
   docker compose up --build -d
   ```

5. **Access the applications:**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs

### Initial Setup

1. **Create a superadmin user:**
   ```bash
   # Access the backend container
   docker compose exec backend bash
   
   # Run the user creation script
   python -c "
   from backend.app.db import SessionLocal
   from backend.app.models import User, UserRole
   from backend.app.api.auth import get_password_hash
   
   db = SessionLocal()
   user = User(
       email='admin@yomatoons.com',
       password_hash=get_password_hash('admin123'),
       role=UserRole.SUPERADMIN
   )
   db.add(user)
   db.commit()
   print('Superadmin user created: admin@yomatoons.com / admin123')
   "
   ```

2. **Login to the frontend and start uploading videos!**

## 📁 Project Structure

```
yomatoons/
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── api/            # API endpoints
│   │   ├── utils/          # Utility modules
│   │   ├── main.py         # FastAPI app
│   │   ├── models.py       # Database models
│   │   ├── tasks.py        # Celery tasks
│   │   └── db.py          # Database config
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/               # React frontend
│   ├── src/
│   │   ├── components/     # React components
│   │   ├── contexts/       # React contexts
│   │   └── App.jsx        # Main app
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml      # Docker services
├── env.example            # Environment template
└── README.md
```

## 🔧 Features

### Core Functionality
- **Video Processing**: FFmpeg-based video combining with intro/outro
- **AI Metadata Generation**: OpenAI-powered title, description, tags, hashtags
- **Thumbnail Creation**: Automatic thumbnail generation with language overlay
- **Multi-platform Upload**: Google Drive integration with Metricool scheduling
- **Progress Tracking**: Real-time processing status and job logs

### User Management
- **Role-based Access**: Superadmin, Admin, User roles
- **JWT Authentication**: Secure token-based authentication
- **User Dashboard**: Personal file management and progress tracking

### Admin Features
- **System Statistics**: File counts, success rates, processing metrics
- **User Management**: View all users and their activity
- **File Management**: Monitor all uploads and processing jobs
- **Logs & Debugging**: Detailed job logs and error tracking
- **Retry Failed Jobs**: Manual retry for failed processing

### Technical Features
- **Scalable Architecture**: Celery workers for parallel processing
- **File Storage**: Google Drive integration for cloud storage
- **Database**: PostgreSQL with SQLAlchemy ORM
- **API-first Design**: RESTful API with comprehensive documentation
- **Containerized**: Full Docker deployment with docker-compose

## 🛠️ Development

### Backend Development

```bash
# Install dependencies
cd backend
pip install -r requirements.txt

# Run development server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Run Celery worker
celery -A app.tasks worker --loglevel=info
```

### Frontend Development

```bash
# Install dependencies
cd frontend
npm install

# Run development server
npm run dev
```

### Database Migrations

```bash
# Generate migration
alembic revision --autogenerate -m "Description"

# Apply migrations
alembic upgrade head
```

## 📊 API Documentation

The API is fully documented with Swagger UI at http://localhost:8000/docs

### Key Endpoints

- `POST /auth/login` - User authentication
- `POST /uploads/submit` - File upload and processing
- `GET /uploads/my-files` - User's files
- `GET /admin/files` - All files (admin)
- `GET /admin/stats` - System statistics
- `GET /admin/logs/{id}` - File processing logs

## 🔐 Security

- JWT token authentication with configurable expiry
- Role-based access control
- File type validation
- File size limits
- Secure credential storage

## 📈 Monitoring

- Real-time processing status
- Detailed job logs
- System health checks
- Performance metrics
- Error tracking and reporting

## 🚀 Production Deployment

### Environment Variables

Ensure all required environment variables are set:

```bash
# Database
DATABASE_URL=postgresql://user:password@postgres:5432/yomatoons
REDIS_URL=redis://redis:6379/0

# Security
JWT_SECRET=your-super-secret-jwt-key

# External Services
OPENAI_API_KEY=your-openai-api-key
GOOGLE_SERVICE_ACCOUNT_JSON={"type":"service_account",...}
GOOGLE_DRIVE_BASE_FOLDER_ID=your-folder-id
METRICOOL_API_KEY=your-metricool-api-key
```

### Scaling

- **Multiple Celery Workers**: Increase `--concurrency` or add more worker containers
- **Database Optimization**: Configure PostgreSQL for production
- **Redis Clustering**: For high-availability task queue
- **Load Balancing**: Use nginx or similar for frontend/backend

### Backup Strategy

- **Database Backups**: Regular PostgreSQL backups
- **File Storage**: Google Drive provides redundancy
- **Configuration**: Version control all configuration files

## 🐛 Troubleshooting

### Common Issues

1. **File Upload Fails**
   - Check file size limits
   - Verify file types are supported
   - Ensure upload directory permissions

2. **Processing Stuck**
   - Check Celery worker logs
   - Verify Redis connection
   - Check FFmpeg installation

3. **Google Drive Upload Fails**
   - Verify service account credentials
   - Check folder permissions
   - Ensure API quotas not exceeded

4. **OpenAI API Errors**
   - Verify API key is valid
   - Check API quota and billing
   - Review rate limiting

### Logs

```bash
# View all logs
docker compose logs

# View specific service logs
docker compose logs backend
docker compose logs celery-worker
docker compose logs frontend
```

## 📝 License

This project is proprietary software. All rights reserved.

## 🤝 Support

For technical support and questions, please contact the development team.

---

**YoMa Toons Automation Platform** - Automating kids' video content creation at scale.
