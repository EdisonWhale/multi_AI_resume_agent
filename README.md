# Resume AI - AI-Powered Resume Optimization Platform

An intelligent resume optimization platform that uses LangGraph v0.6 multi-agent orchestration to transform resumes for ATS (Applicant Tracking System) compatibility and job matching. The system features a simplified, conversation-driven architecture with PostgreSQL-only persistence and human-in-the-loop validation.

## 🚀 Features

- **v1.2 Architecture**: LangGraph v0.6 Supervisor + Workers pattern with PostgreSQL-only persistence
- **Thread-based Conversations**: Single dialogue entry point with stateful multi-round conversations
- **Specialized Workers**: BulletPolisher, ATS Matcher, and Document Parser agents with intelligent routing
- **ATS Optimization**: Keyword density analysis, structure assessment, and quantification scoring
- **Document Processing**: Support for PDF, DOCX, TXT with extensible parsing framework
- **Human-in-the-Loop**: Interactive approval workflow with interrupt/resume capabilities
- **PostgreSQL Persistence**: LangGraph PostgresSaver + PostgresStore for thread state and memory
- **JSON Resume Standard**: Uses JSON Resume format for structured data representation
- **Observability**: Structured logging and error tracking with OpenAI integration

## 🏗️ v1.2 Architecture

```
[Client] → [/threads/{id}/chat] → [ThreadSupervisor] → [Specialized Workers] → [PostgreSQL]
```

### Core Flow
```
User Message → Intent Analysis → Command Routing → Worker Execution → Thread Update → Response
                                   |
                    ┌──────────────┼──────────────┐
                    v              v              v
           [BulletPolisher]  [ATS Matcher]  [JD Parser]
           (Resume optimization) (Job matching)  (Content extraction)
                    |              |              |
                    v              v              v
              [Polish Results] [ATS Score]  [Structured Data]
                    |              |              |
                    └──────────────┼──────────────┘
                                   v
                          [Human Approval] → [Apply Changes]
```

### Core Workers (v1.2)

- **BulletPolisher**: Core resume optimization with impact quantification and keyword integration
- **ATS Matcher**: Job description alignment scoring with keyword overlap analysis
- **Document Parser**: Resume/JD content extraction with structured output
- **ThreadSupervisor**: LangGraph v0.6 orchestrator with Command routing and HITL support

### Tech Stack (v1.2)

- **API**: FastAPI with async support, automatic OpenAPI documentation
- **Orchestration**: LangGraph v0.6 with Supervisor + Workers pattern
- **Database**: PostgreSQL-only with PostgresSaver (checkpointing) + PostgresStore (memory)
- **LLM**: OpenAI GPT models with graceful fallback for missing dependencies
- **Processing**: Simplified document parsing with extensible agent framework
- **Observability**: Structured logging with error handling and cost tracking

## 🛠️ Quick Start

### Prerequisites

- **Docker & Docker Compose**: Version 3.8+ required
- **OpenAI API Key**: For LLM agents (required for full functionality)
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
   # DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/resume_ai
   ```

3. **Start development environment**:
   ```bash
   # This will build images, start PostgreSQL, and run migrations
   make dev
   ```

4. **Access services**:
   - **API**: http://localhost:8000
   - **API Documentation**: http://localhost:8000/docs
   - **Database Admin (Adminer)**: http://localhost:8080 (user: postgres, password: password, server: postgres, database: resume_ai)

### Manual Setup

If you prefer step-by-step manual setup:

```bash
# 1. Start PostgreSQL and API
docker-compose up -d

# 2. Wait for services to be ready (check health)
docker-compose ps

# 3. Run database migrations
docker-compose exec api python -m resume_ai.cli migrate

# 4. Test v1.2 functionality
python test_v12_workflow.py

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

# 4. Set up PostgreSQL (required)
# You'll need a running PostgreSQL instance

# 5. Configure environment
cp .env.example .env
# Edit DATABASE_URL and OPENAI_API_KEY in .env

# 6. Run migrations
python -m resume_ai.cli migrate

# 7. Start the application
python -m resume_ai.main
```

## 📋 v1.2 Usage

### Thread-based API

The v1.2 API uses a conversation-based approach with thread management:

#### Core Endpoints
- `GET /health` - Health check endpoint
- `GET /docs` - Interactive API documentation (Swagger UI)
- `GET /redoc` - Alternative API documentation

#### Thread Management (v1.2)
- `POST /threads/` - Create new conversation thread
- `POST /threads/{id}/chat` - Send message to thread (main entry point)
- `GET /threads/{id}` - Get thread status and history
- `POST /threads/{id}/confirm` - Confirm HITL actions
- `POST /threads/{id}/export` - Export final resume
- `DELETE /threads/{id}` - Delete thread and data

### Example Usage

#### 1. Create Thread
```bash
curl -X POST http://localhost:8000/threads/ \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user123",
    "job_description": "Senior Python Developer with FastAPI experience",
    "user_preferences": {"tone": "professional"}
  }'
```

#### 2. Chat with AI
```bash
curl -X POST http://localhost:8000/threads/{thread_id}/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Please optimize my resume bullets for better impact"
  }'
```

#### 3. Get Thread Status
```bash
curl http://localhost:8000/threads/{thread_id}
```

### CLI Commands

```bash
# Database management
python -m resume_ai.cli migrate
python -m resume_ai.cli create-migration "description"

# Health checks
python -m resume_ai.cli check-health

# Show configuration
python -m resume_ai.cli show-config

# Test v1.2 components
python test_v12_workflow.py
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
- `GET /threads/{id}` - Thread status and progress

### Observability (v1.2)

- **Structured Logging**: JSON logs with thread context
- **Error Tracking**: Comprehensive exception handling
- **LLM Integration**: Token usage and cost tracking
- **Thread Analytics**: Conversation flow and completion rates

### Key Metrics

- Thread completion rates
- Worker execution success rates
- ATS score improvements
- Response times and error rates
- OpenAI token usage and costs

## 🚀 Production Deployment

### Production Setup

```bash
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

# Database (Required)
DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/dbname

# LangGraph (Required for v1.2)
LANGGRAPH_CHECKPOINTER=postgres
LANGGRAPH_STORE_TYPE=postgres

# OpenAI (Required for full functionality)
OPENAI_API_KEY=your-openai-key
OPENAI_MODEL=gpt-4o

# Optional observability
LANGFUSE_SECRET_KEY=your-langfuse-key
SENTRY_DSN=your-sentry-dsn
```

## 🧪 Testing

### v1.2 Test Framework

```bash
# Test v1.2 core components
python test_v12_simple.py

# Test full workflow (requires OpenAI key)
python test_v12_workflow.py

# Test integration
python test_v12_integration.py

# Run unit tests
make test
```

### Test Structure

```
tests/
├── unit/           # Unit tests
├── integration/    # Integration tests  
├── e2e/           # End-to-end tests
└── fixtures/      # Test data

# v1.2 specific tests
test_v12_simple.py      # Basic component tests
test_v12_workflow.py    # Full workflow tests
test_v12_integration.py # Integration tests
```

## 📝 Configuration

### Environment Files

- `.env.example` - v1.2 template with PostgreSQL-only configuration
- `.env` - Local development settings
- `docker-compose.override.yml` - Development overrides

### Key v1.2 Settings

```bash
# Core application
APP_NAME="Resume AI"
DEBUG=true
LOG_LEVEL=INFO

# Database (Required)
DATABASE_URL="postgresql+asyncpg://postgres:password@localhost:5432/resume_ai"

# LangGraph v0.6 (Required)
LANGGRAPH_CHECKPOINTER="postgres"
LANGGRAPH_STORE_TYPE="postgres"

# OpenAI (Required for full functionality)
OPENAI_API_KEY="your-openai-api-key"
OPENAI_MODEL="gpt-4o"

# Processing limits
MAX_FILE_SIZE_MB=10
PROCESSING_SUPPORTED_FILE_TYPES="pdf,docx,txt"
```

## 🔒 Security

### Data Protection

- PII detection and masking capabilities
- Secure PostgreSQL storage with encryption
- Audit logging for all thread operations

### API Security

- CORS configuration
- Security headers
- Input validation and sanitization
- SQL injection prevention

### Thread Security

- Thread isolation per user
- Secure state management
- Data retention policies

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Install pre-commit hooks: `make install-hooks`
4. Test v1.2 components: `python test_v12_workflow.py`
5. Ensure all checks pass: `make check`
6. Submit a pull request

### Code Standards

- Python 3.11+
- Black code formatting
- Type hints required
- v1.2 architecture compliance
- Conventional commits

## 📄 License

MIT License - see LICENSE file for details.

## 🆘 Support

- Documentation: See `/docs` directory and `docs/v12_usage_guide.md`
- Issues: GitHub Issues
- v1.2 Testing: Run `python test_v12_workflow.py` for validation

## 🔄 v1.2 Roadmap

- [x] PostgreSQL-only architecture
- [x] LangGraph v0.6 Supervisor + Workers
- [x] Thread-based conversations
- [x] Core workers (BulletPolisher, ATS, Parser)
- [ ] Enhanced ATS scoring with embeddings
- [ ] Frontend interface for thread management
- [ ] Authentication and user management
- [ ] Advanced document processing
- [ ] Multi-language support