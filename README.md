# Resume AI - AI-Powered Resume Optimization Platform

An intelligent resume optimization platform that uses LangGraph multi-agent orchestration to transform resumes for ATS (Applicant Tracking System) compatibility and job matching. The system provides evidence-based resume improvements with explainable scoring and human-in-the-loop validation.

## 🚀 Features

- **Multi-Agent Architecture**: LangGraph orchestrator managing specialized agents for parsing, ATS analysis, HR review, rewriting, and fact-checking
- **ATS Optimization**: Composite scoring system using BM25 + semantic similarity with keyword coverage analysis
- **Document Processing**: Support for PDF, DOCX, TXT, and image uploads with OCR capabilities
- **Vector Search**: Qdrant-powered hybrid search (BM25 + embeddings) with cross-encoder reranking
- **Real-time Workflows**: Interactive workflow execution with pause/resume and human-in-the-loop validation
- **Observability**: Complete LLM call tracing with Langfuse, OpenTelemetry, and Sentry integration
- **JSON Resume Standard**: Uses JSON Resume format with coordinate mapping for UI highlighting
- **Fact Checking**: Consistency validation and hallucination prevention

## 🏗️ Architecture

```
Upload → Parse → Normalize → ATS Match → HR Review → Rewrite → Fact Check → Style → Export
```

### Data Flow
```
[User Upload] → [FastAPI API] → [LangGraph Master Workflow]
                                         |
                     ┌───────────────────┼───────────────────┐
                     v                   v                   v
              [Parsing Agent]     [ATS Agent]        [HR Review Agent]
              (Unstructured,      (BM25 + Embedding  (Professional
               PyMuPDF, OCR)       Similarity)        Assessment)
                     |                   |                   |
                     v                   v                   v
              [JSON Resume]       [ATS Report]        [HR Feedback]
                     |                   |                   |
                     └───────────────────┼───────────────────┘
                                         v
                                [Rewrite Agent] → [Fact Check Agent]
                                (JSONPatch       (Consistency
                                 Suggestions)     Validation)
                                         |
                                         v
                                [Human Approval] → [Apply Changes]
```

### Core Agents

- **Parsing Agent**: Document extraction with coordinate mapping (Unstructured, PyMuPDF, Tesseract OCR)
- **ATS Matching Agent**: Composite scoring (35% keyword + 30% semantic + 15% quantification + 10% seniority + 10% requirements)
- **HR Review Agent**: Professional feedback with hire likelihood assessment
- **Rewrite Agent**: Content optimization with evidence-based suggestions and JSONPatch operations
- **Fact-check Agent**: Consistency validation using rule-based checks + LLM verification

### Tech Stack

- **API**: FastAPI with async support, automatic OpenAPI documentation
- **Orchestration**: LangGraph for stateful multi-agent workflows with checkpointing
- **Database**: PostgreSQL with async SQLAlchemy, Alembic migrations
- **Vector DB**: Qdrant for hybrid search (BM25 + text-embedding-3-large)
- **Cache**: Redis for session state and result caching
- **Storage**: S3/MinIO for secure file storage with encryption
- **LLM**: OpenAI GPT models with local model fallback strategy
- **Observability**: Langfuse (LLM tracing), OpenTelemetry (distributed tracing), Sentry (error monitoring)

## 🛠️ Quick Start

### Prerequisites

- **Docker & Docker Compose**: Version 3.8+ required
- **OpenAI API Key**: For LLM agents (required)
- **Python 3.11+**: If running without Docker
- **Git**: For version control

### Development Setup

1. **Clone and setup**:
   ```bash
   git clone <repository>
   cd resume-ai
   chmod +x scripts/dev-setup.sh
   make setup
   ```

2. **Configure environment**:
   ```bash
   # Copy example environment file
   cp .env.example .env
   
   # Edit .env with your settings (minimum required):
   # OPENAI_API_KEY=your-openai-api-key-here
   # LANGFUSE_SECRET_KEY=optional-for-observability
   # LANGFUSE_PUBLIC_KEY=optional-for-observability
   ```

3. **Start development environment**:
   ```bash
   # This will build images, start services, and run migrations
   make dev
   ```

4. **Access services**:
   - **API**: http://localhost:8000
   - **API Documentation**: http://localhost:8000/docs
   - **Database Admin (Adminer)**: http://localhost:8080 (user: postgres, password: password, server: postgres, database: resume_ai)
   - **Redis Commander**: http://localhost:8081
   - **MinIO Console**: http://localhost:9001 (admin/minioadmin)
   - **Qdrant Dashboard**: http://localhost:6333/dashboard

### Manual Setup

If you prefer step-by-step manual setup:

```bash
# 1. Start all services
docker-compose up -d

# 2. Wait for services to be ready (check health)
docker-compose ps

# 3. Run database migrations
docker-compose exec api python -m resume_ai.cli migrate

# 4. Verify health
docker-compose exec api python -m resume_ai.cli check-health

# 5. View logs
docker-compose logs -f api
```

### Local Development (without Docker)

```bash
# 1. Install Python 3.11+
# 2. Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -e ".[dev]"

# 4. Set up external services (PostgreSQL, Redis, Qdrant)
# You'll need to install and configure these separately

# 5. Run migrations
python -m resume_ai.cli migrate

# 6. Start the application
python -m resume_ai.main
```

## 📋 Usage

### API Endpoints

The API follows RESTful conventions and provides comprehensive OpenAPI documentation at `/docs`.

#### Core Endpoints
- `GET /health` - Health check endpoint
- `GET /docs` - Interactive API documentation (Swagger UI)
- `GET /redoc` - Alternative API documentation

#### Authentication
- `POST /api/v1/auth/login` - User authentication
- `POST /api/v1/auth/refresh` - Refresh access token
- `GET /api/v1/auth/profile` - Get user profile
- `POST /api/v1/auth/logout` - User logout

#### File Upload
- `POST /api/v1/upload/resume` - Upload resume file (PDF, DOCX, TXT, images)
- `GET /api/v1/upload/supported-types` - Get supported file types and limits
- `GET /api/v1/upload/{file_id}/status` - Check upload processing status

#### Workflow Management
- `POST /api/v1/workflow/start` - Start optimization workflow
- `GET /api/v1/workflow/{workflow_id}` - Get workflow status and progress
- `POST /api/v1/workflow/{workflow_id}/resume` - Resume paused workflow with user input
- `POST /api/v1/workflow/{workflow_id}/cancel` - Cancel running workflow

#### Resume Management
- `GET /api/v1/resume` - List user resumes with metadata
- `GET /api/v1/resume/{resume_id}` - Get resume details
- `GET /api/v1/resume/{resume_id}/versions` - Get all resume versions
- `POST /api/v1/resume/{resume_id}/apply-patch` - Apply JSONPatch operations
- `GET /api/v1/resume/{resume_id}/export/{version_id}` - Export resume in various formats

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