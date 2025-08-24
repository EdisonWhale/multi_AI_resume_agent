# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Resume AI is an AI-powered resume optimization platform featuring a multi-agent architecture for ATS (Applicant Tracking System) optimization and job matching. The system consists of a FastAPI backend with PostgreSQL database and a React TypeScript frontend.

## Development Commands

### Quick Start
```bash
# Start full stack with Docker (recommended)
docker-compose up -d

# Start backend only (local development)
python start.py --dev

# Install dependencies
pip install -e ".[dev]"

# Initialize database
python -m resume_ai.cli init-db
```

### Backend Development
```bash
# Start API server with auto-reload
python start.py --dev
# or
uvicorn src.resume_ai.api.app:app --reload --reload-dir src

# Run specific test file
python src/resume_ai/tests/test_openai_integration.py

# Type checking
mypy src/

# Code formatting
black src/
isort src/

# Linting
flake8 src/

# Security scanning
bandit -r src/
```

### Frontend Development
```bash
cd Frontend

# Install dependencies
npm install

# Start development server
npm run dev

# Build for production
npm run build

# Lint and fix
npm run lint:fix
```

### Database Management
```bash
# Initialize database tables
python -m resume_ai.cli init-db

# Access database admin (when running Docker)
# Visit http://localhost:8080 (user: postgres, password: password)
```

### Testing
```bash
# Run end-to-end tests
python src/resume_ai/tests/test_end_to_end.py

# Run OpenAI integration tests
python src/resume_ai/tests/test_openai_integration.py

# Run demo with simulated functionality
python demo.py
python demo.py --interactive
```

## Architecture

### Multi-Agent System
The system uses a **LangGraph-based thread supervisor** pattern with specialized agents:

- **ThreadSupervisor**: Orchestrates agent execution using LangGraph workflows
- **ParsingAgent**: Document content extraction and structure analysis
- **ATSAgent**: Job description matching with keyword analysis and scoring
- **HRAgent**: Resume analysis from HR perspective
- **RewriteAgent**: Resume optimization with bullet point enhancement
- **FactCheckAgent**: Validation of claims and consistency checking

### Agent Integration Pattern
Agents inherit from `BaseAgent` (src/resume_ai/agents/base_agent.py) and implement:
```python
async def execute(self, **kwargs) -> Dict[str, Any]:
    """Core agent execution logic"""
```

### Thread-Based Architecture (v1.2)
The system uses a **thread-based dialogue system** replacing the older conversation architecture:

- **ThreadState**: LangGraph state management with message history
- **PostgreSQL Checkpointer**: Thread persistence using LangGraph PostgresSaver
- **Message Types**: Proper LangChain message handling (HumanMessage, AIMessage, ToolMessage)

Key files:
- `src/resume_ai/schemas/threads.py` - Thread state and message schemas
- `src/resume_ai/workflows/modern_thread_supervisor.py` - LangGraph workflow implementation
- `src/resume_ai/api/routes/threads.py` - Thread management endpoints

### Database Architecture
- **PostgreSQL**: Primary database with async SQLAlchemy ORM
- **LangGraph Checkpoints**: Thread state persistence in PostgreSQL
- **Models**: Located in `src/resume_ai/models/`

### OpenAI Integration
The system uses **OpenAI Responses API** (not deprecated Completions API):
- **GPT-5 Model**: Latest model with structured output
- **Rate Limiting**: Built-in request management
- **Token Management**: Cost tracking and estimation
- **Error Handling**: Comprehensive retry and fallback logic

Key service: `src/resume_ai/services/openai_service.py`

## Configuration

### Environment Variables (.env)
```bash
# Core Application
DEBUG=true
LOG_LEVEL=INFO
SECRET_KEY=dev-secret-key-change-in-production

# Database (Required)
DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/resume_ai

# OpenAI (Required for full functionality)
OPENAI_API_KEY=your-openai-api-key-here
OPENAI_MODEL=gpt-5

# LangGraph Thread System
LANGGRAPH_CHECKPOINTER=postgres
LANGGRAPH_STORE_TYPE=postgres

# Processing Limits
MAX_FILE_SIZE_MB=10
PROCESSING_SUPPORTED_FILE_TYPES=pdf,docx,txt
```

### Settings Management
Configuration is managed through Pydantic settings in `src/resume_ai/core/config.py`:
- **Nested settings**: Database, OpenAI, LangGraph, Processing
- **Environment validation**: Automatic type checking and validation
- **Default values**: Sensible defaults for development

## Key Dependencies

### Backend Stack
- **FastAPI**: Web framework with automatic OpenAPI docs
- **LangGraph**: Workflow orchestration and state management
- **LangChain**: LLM integration and message handling
- **SQLAlchemy**: Async ORM with PostgreSQL
- **Pydantic**: Data validation and settings management
- **Unstructured**: Document processing (PDF, DOCX, TXT)

### Frontend Stack
- **React 18**: Modern React with hooks
- **TypeScript**: Type-safe JavaScript
- **Vite**: Fast build tool and dev server
- **Tailwind CSS**: Utility-first styling
- **React Query**: Server state management
- **Zustand**: Client state management

## Development Patterns

### Error Handling
The system uses custom exception hierarchy in `src/resume_ai/core/exceptions.py`:
- **ResumeAIException**: Base exception with error codes
- **AgentExecutionError**: Agent-specific errors
- **WorkflowError**: LangGraph workflow errors
- **ExternalServiceError**: Third-party service failures

### Logging
Structured logging using `structlog` with request tracing:
```python
from ..core.logging import get_logger
logger = get_logger(__name__)
```

### Async Patterns
The codebase is fully async:
- All database operations use async SQLAlchemy
- Agent execution is async
- FastAPI endpoints are async
- LangGraph workflows support async execution

### Code Quality Standards
- **Type hints**: All functions must have type annotations
- **Line length**: 88 characters (Black configuration)
- **Import sorting**: isort with Black profile
- **Security**: Bandit security scanning enabled

## Service Endpoints

### Health & Documentation
- `GET /health` - Application health check
- `GET /docs` - Interactive API documentation (Swagger UI)
- `GET /redoc` - Alternative API documentation

### API Endpoints (v1.2)
- `POST /api/v1/threads/` - Create new thread
- `GET /api/v1/threads/{thread_id}` - Get thread state
- `POST /api/v1/threads/{thread_id}/messages` - Send message to thread
- `POST /api/v1/upload/` - Upload and process documents

## Debugging Tips

### Common Issues
1. **OpenAI API Key**: Ensure `OPENAI_API_KEY` is set in `.env`
2. **Database Connection**: Check PostgreSQL is running and DATABASE_URL is correct
3. **Import Errors**: Use `pip install -e ".[dev]"` for editable installation
4. **Thread Persistence**: Verify LangGraph PostgresSaver is properly initialized

### Debugging Commands
```bash
# Check service health
curl http://localhost:8000/health

# Verify database connection
python -m resume_ai.cli init-db

# Test OpenAI integration
python src/resume_ai/tests/test_openai_integration.py

# Run interactive demo
python demo.py --interactive
```

### Logging Configuration
Set `LOG_LEVEL=DEBUG` in `.env` for detailed logging output. All services use structured logging with request tracing for debugging.

## Testing Philosophy

- **Integration Tests**: Test actual OpenAI API integration
- **Mock Services**: Use mocks for expensive operations during development
- **End-to-End**: Validate complete user workflows
- **Agent Testing**: Test individual agent execution patterns

The system includes comprehensive test scripts for validating functionality without requiring external dependencies.