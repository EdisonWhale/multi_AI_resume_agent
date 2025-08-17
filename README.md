# Resume AI - AI-Powered Resume Optimization Platform

An intelligent resume optimization platform that uses multi-agent orchestration to transform resumes for ATS compatibility and job matching.

## 🚀 Features

- **Multi-Agent Architecture**: LangGraph orchestrator with specialized agents
- **ATS Optimization**: Intelligent keyword matching and semantic analysis  
- **Document Processing**: Support for PDF, DOCX, TXT, and image uploads
- **Vector Search**: Qdrant-powered semantic search and matching
- **Real-time Workflows**: Interactive workflow execution with human-in-the-loop
- **Modern Stack**: FastAPI, PostgreSQL, Redis, Docker-ready

## 🏗️ Architecture

```
[User] --> [FastAPI API]
              |
              v
    [LangGraph Orchestrator]
              |
    ┌─────────┼─────────┐
    v         v         v
[Parsing   [ATS      [Rewrite
 Agent]    Agent]    Agent]
    |         |         |
    v         v         v
[File     [Vector   [Content
 Store]    Store]   Cache]
```

### Core Components

- **Master Agent**: LangGraph-based workflow orchestration
- **Parsing Agent**: Document extraction (Unstructured + OCR)
- **ATS Matching Agent**: BM25 + semantic similarity scoring
- **HR Review Agent**: Professional feedback and recommendations
- **Rewrite Agent**: Content optimization with JSONPatch
- **Fact-check Agent**: Consistency validation

### Tech Stack

- **API**: FastAPI with async support
- **Orchestration**: LangGraph for multi-agent workflows
- **Database**: PostgreSQL with async SQLAlchemy
- **Vector DB**: Qdrant for semantic search
- **Cache**: Redis for session and result caching
- **Storage**: S3/MinIO for file storage
- **LLM**: OpenAI GPT models with local fallback
- **Observability**: Langfuse + OpenTelemetry

## 🛠️ Quick Start

### Prerequisites

- Docker & Docker Compose
- OpenAI API key (or local LLM setup)

### Development Setup

1. **Clone and setup**:
   ```bash
   git clone <repository>
   cd resume-ai
   make setup
   ```

2. **Configure environment**:
   ```bash
   cp .env.example .env
   # Edit .env with your API keys and settings
   ```

3. **Start development environment**:
   ```bash
   make dev
   ```

4. **Access services**:
   - API: http://localhost:8000
   - API Docs: http://localhost:8000/docs
   - Database Admin: http://localhost:8080
   - Redis Commander: http://localhost:8081
   - MinIO Console: http://localhost:9001

### Manual Setup

If you prefer manual setup:

```bash
# Start services
docker-compose up -d

# Run migrations
docker-compose exec api python -m resume_ai.cli migrate

# Check health
docker-compose exec api python -m resume_ai.cli check-health
```

## 📋 Usage

### API Endpoints

#### Authentication
- `POST /api/v1/auth/login` - User authentication
- `GET /api/v1/auth/profile` - Get user profile

#### File Upload
- `POST /api/v1/upload/resume` - Upload resume file
- `GET /api/v1/upload/supported-types` - Get supported file types

#### Workflow Management
- `POST /api/v1/workflow/start` - Start optimization workflow
- `GET /api/v1/workflow/{id}` - Get workflow status
- `POST /api/v1/workflow/{id}/apply-patch` - Apply suggested changes

#### Resume Management
- `GET /api/v1/resume` - List user resumes
- `GET /api/v1/resume/{id}/versions` - Get resume versions
- `POST /api/v1/resume/{id}/apply-patch` - Apply patches
- `GET /api/v1/resume/{id}/export/{version}` - Export resume

### CLI Commands

```bash
# Database management
python -m resume_ai.cli init-db
python -m resume_ai.cli migrate
python -m resume_ai.cli create-migration "description"

# Health checks
python -m resume_ai.cli check-health

# Show configuration
python -m resume_ai.cli show-config
```

## 🔧 Development

### Code Quality

```bash
# Run tests
make test

# Lint code
make lint

# Format code
make format

# Run all checks
make check
```

### Database Operations

```bash
# Create migration
make migration

# Run migrations
make migrate

# Rollback migration
make rollback
```

### Docker Commands

```bash
# Build images
make build

# View logs
make logs

# Open shell
make shell

# Restart API
make restart-api
```

## 📊 Monitoring

### Health Endpoints

- `GET /health` - Basic health check
- `GET /api/v1/workflow/{id}` - Workflow status with traces

### Observability Stack

- **Langfuse**: LLM call tracing and cost monitoring
- **OpenTelemetry**: Distributed tracing
- **Sentry**: Error monitoring and alerting
- **Structured Logging**: JSON logs with correlation IDs

### Key Metrics

- Workflow completion rates
- ATS score improvements  
- User patch acceptance rates
- LLM token usage and costs
- API response times

## 🚀 Production Deployment

### Production Setup

```bash
# Create production secrets
docker secret create postgres_password password.txt
docker secret create minio_user user.txt
docker secret create minio_password password.txt

# Deploy with production configuration
make prod
```

### Environment Variables

Key production variables:

```bash
# Core settings
DEBUG=false
LOG_LEVEL=INFO
SECRET_KEY=your-secret-key

# Database
DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/dbname

# OpenAI
OPENAI_API_KEY=your-openai-key

# Observability
LANGFUSE_SECRET_KEY=your-langfuse-key
SENTRY_DSN=your-sentry-dsn
```

## 🧪 Testing

### Test Structure

```
tests/
├── unit/           # Unit tests
├── integration/    # Integration tests
├── e2e/           # End-to-end tests
└── fixtures/      # Test data
```

### Running Tests

```bash
# All tests
make test

# Specific test categories
pytest tests/unit/ -v
pytest tests/integration/ -v
pytest tests/e2e/ -v

# With coverage
pytest --cov=resume_ai tests/
```

## 📝 Configuration

### Environment Files

- `.env.example` - Template with all options
- `.env` - Local development settings
- `docker-compose.override.yml` - Development overrides

### Key Settings

```python
# Core application
APP_NAME=resume-ai
DEBUG=false
LOG_LEVEL=INFO

# Rate limiting
RATE_LIMIT_REQUESTS_PER_MINUTE=60
MAX_CONCURRENT_WORKFLOWS=5

# Processing limits
MAX_FILE_SIZE_MB=10
WORKFLOW_TIMEOUT_MINUTES=30
```

## 🔒 Security

### Authentication

- JWT-based authentication
- Refresh token rotation
- Rate limiting per user

### Data Protection

- PII detection and masking
- Encrypted file storage
- Audit logging for all operations

### API Security

- CORS configuration
- Security headers
- Input validation
- SQL injection prevention

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Install pre-commit hooks: `make install-hooks`
4. Make changes and ensure tests pass
5. Submit a pull request

### Code Standards

- Python 3.11+
- Black code formatting
- Type hints required
- 90%+ test coverage
- Conventional commits

## 📄 License

MIT License - see LICENSE file for details.

## 🆘 Support

- Documentation: See `/docs` directory
- Issues: GitHub Issues
- Discussions: GitHub Discussions

## 🔄 Roadmap

- [ ] Multi-language support
- [ ] Advanced analytics dashboard
- [ ] Custom prompt templates
- [ ] Integration with job boards
- [ ] Mobile application
- [ ] Enterprise SSO