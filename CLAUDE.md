# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is an AI-powered resume optimization platform with multi-agent architecture for ATS (Applicant Tracking System) optimization and job matching. The system features FastAPI-based backend with specialized agents for resume processing, document analysis, and HR evaluation. The project is currently in active development with core components implemented.

## Current Architecture

The system is built with:

- **API Layer**: FastAPI with async support and automatic OpenAPI documentation
- **Multi-Agent System**: Specialized agents for different processing tasks
- **Database**: PostgreSQL with SQLAlchemy ORM and async support
- **Document Processing**: Support for PDF, DOCX, TXT with structured extraction
- **Thread System**: Partial implementation for conversational workflows (in development)
- **LLM Integration**: OpenAI GPT models with structured output support
- **Observability**: Structured logging and comprehensive error handling

## Core Data Flow

```
API Request → FastAPI Route → Agent Selection → LLM Processing → Structured Response
```

**Current Processing Flow**:
1. API receives request with resume/job data
2. Router selects appropriate agent(s)
3. Agent processes input using OpenAI models
4. Structured output returned via Pydantic schemas
5. Results stored in PostgreSQL database

**Implemented Agents**:
- **Parsing Agent**: Document content extraction and structure analysis
- **ATS Agent**: Job description matching with keyword analysis 
- **HR Agent**: Resume assessment from HR perspective
- **Rewrite Agent**: Resume optimization and bullet enhancement
- **Fact-check Agent**: Validation of claims and consistency

## Key Technical Concepts

### Base Agent Architecture
- **BaseAgent**: Abstract base class with generic input/output typing
- **Type Safety**: Pydantic schemas for input validation and output structure
- **Error Handling**: Comprehensive exception handling with structured errors
- **Execution Metrics**: Token usage, cost tracking, and performance monitoring
- **Timeout Management**: Configurable timeouts with async execution

### Agent Implementation Pattern
```python
class MyAgent(BaseAgent[InputSchema, OutputSchema]):
    @property
    def input_schema(self) -> Type[InputSchema]: ...
    
    @property  
    def output_schema(self) -> Type[OutputSchema]: ...
    
    async def _execute_core_logic(self, input_data: InputSchema) -> OutputSchema: ...
```

### Configuration Management
- **Pydantic Settings**: Type-safe configuration with environment variable support
- **Nested Configuration**: Organized into logical groups (database, openai, langgraph, etc.)
- **Graceful Fallbacks**: System continues to function without OpenAI API key
- **Docker Integration**: Complete environment configuration via docker-compose

### Current Database Models
- **Base Models**: SQLAlchemy 2.0 with async support
- **UUID Primary Keys**: Using PostgreSQL UUID type
- **Timestamp Mixins**: Automatic created_at/updated_at tracking
- **Type Annotations**: Full type mapping for PostgreSQL-specific types

## Development Status

### ✅ Completed Components
- **FastAPI Application**: Core web framework with health endpoints and error handling
- **Agent Architecture**: BaseAgent abstract class with type-safe implementations
- **Multi-Agent System**: Parsing, ATS, HR, Rewrite, and Fact-check agents
- **Database Integration**: SQLAlchemy 2.0 with PostgreSQL and async support
- **Configuration System**: Pydantic Settings with environment variable management
- **Docker Environment**: Complete containerized development setup
- **Document Processing**: Unstructured library integration for PDF/DOCX/TXT
- **Thread API Structure**: Partial thread-based API implementation
- **Demo System**: Comprehensive simulation of all agent functionalities
- **Quick Start Scripts**: Automated setup and development workflow

### 🚧 In Development  
- **Thread Supervisor**: LangGraph-based workflow orchestration
- **Database Models**: Complete schema implementation and migrations
- **Agent Integration**: Full workflow orchestration between agents
- **Error Handling**: Production-ready exception handling and recovery
- **LLM Service**: Complete OpenAI integration with fallback strategies

### ⏳ Planned Features
- **Frontend Interface**: Web UI for resume processing workflows
- **Authentication**: User management and session handling
- **Advanced ATS**: Semantic analysis with embedding models
- **Export Systems**: Multiple format output (PDF, DOCX, etc.)
- **Production Deployment**: Kubernetes and CI/CD pipeline

## Development Workflow

### Quick Start Commands
```bash
# Start development environment
python start.py                    # Basic start with requirement checks
python start.py --dev             # Development mode with auto-reload
python start.py --check-only       # Check requirements only

# Docker development
docker-compose up -d               # Start all services
docker-compose logs -f api         # View API logs
docker-compose exec api bash       # Access API container

# Testing
python demo.py                     # Run comprehensive demo
python demo.py --interactive       # Interactive demo mode
python src/resume_ai/tests/test_end_to_end.py    # Test workflow
```

### Code Quality Tools
```bash
# Formatting and linting (defined in pyproject.toml)
black src/                         # Code formatting
isort src/                         # Import sorting  
flake8 src/                        # Linting
mypy src/                          # Type checking
bandit -r src/                     # Security scanning
```

## Agent Implementations

### Parsing Agent (`src/resume_ai/agents/parsing/`)
- **Status**: ✅ **Implemented with extractors**
- **Purpose**: Document content extraction and structure analysis
- **Features**: PDF/DOCX/TXT processing, text extraction, structure identification
- **Output**: Structured data with sections, contact info, work history, skills
- **Tools**: Unstructured library, PyMuPDF, custom extractors

### ATS Agent (`src/resume_ai/agents/ats/`)  
- **Status**: ✅ **Basic implementation with matching logic**
- **Purpose**: Job description alignment and ATS scoring
- **Features**: Keyword analysis, gap identification, scoring algorithms
- **Output**: ATS compatibility score, missing keywords, recommendations
- **Enhancement Path**: Ready for semantic analysis and embedding models

### HR Agent (`src/resume_ai/agents/hr/`)
- **Status**: ✅ **Implemented with analyzers**  
- **Purpose**: Resume assessment from HR perspective
- **Features**: Experience analysis, skill assessment, culture fit evaluation
- **Output**: HR evaluation with strengths, concerns, interview recommendations
- **Tools**: Experience analyzers, skill matchers, assessment frameworks

### Rewrite Agent (`src/resume_ai/agents/rewrite/`)
- **Status**: ✅ **Implemented with optimizers**
- **Purpose**: Resume enhancement and bullet point optimization  
- **Features**: STAR method application, quantification, impact enhancement
- **Output**: Optimized content with improvement explanations
- **Tools**: Content optimizers, quantification engines, style enhancers

### Fact-check Agent (`src/resume_ai/agents/factcheck/`)
- **Status**: ✅ **Implemented with validators**
- **Purpose**: Content validation and consistency checking
- **Features**: Date validation, claim verification, consistency analysis
- **Output**: Validation report with flagged issues and confidence scores
- **Tools**: Validation engines, consistency checkers, plausibility analyzers

## API Structure

### Current API Routes

**Core Endpoints**:
- `GET /health`: Application health check
- `GET /docs`: Interactive Swagger documentation
- `GET /redoc`: Alternative API documentation

**Thread Management** (Partial Implementation):
- `POST /threads/`: Create new conversation thread
- `GET /threads/`: List user threads with pagination
- `GET /threads/{thread_id}`: Get thread details and message history  
- `POST /threads/{thread_id}/chat`: Send message and get AI response
- `POST /threads/{thread_id}/confirm`: Confirm HITL actions
- `POST /threads/{thread_id}/export`: Export thread results
- `DELETE /threads/{thread_id}`: Delete thread and data

**Supporting Routes**:
- `/upload/`: File upload and processing endpoints
- `/resume/`: Resume CRUD operations
- `/workflow/`: Processing workflow management

### Database Models

**Base Infrastructure**:
- **Base**: SQLAlchemy 2.0 declarative base with PostgreSQL UUID support
- **TimestampMixin**: Automatic created_at/updated_at tracking
- **UUIDMixin**: UUID primary key generation

**Current Schema** (Basic implementation):
- Thread and conversation state models (in development)
- User and session management structures
- Resume and job description storage models

## Key Features

### Document Processing Pipeline
- **Multi-format Support**: PDF, DOCX, TXT with unified extraction interface
- **Structured Output**: Consistent JSON schema across all document types
- **Error Recovery**: Graceful handling of malformed or corrupted files
- **Extensible Architecture**: Plugin system for additional format support

### LLM Integration
- **OpenAI Models**: GPT-4o and GPT-4o-mini with structured output support
- **Fallback Strategy**: Graceful degradation when API keys unavailable
- **Cost Optimization**: Token usage tracking and model selection strategies
- **Rate Limiting**: Built-in rate limiting and retry logic

### Configuration System
- **Environment-based**: Complete configuration via .env files
- **Type Safety**: Pydantic models with validation and parsing
- **Development vs Production**: Separate configuration profiles
- **Docker Integration**: Seamless container environment setup

## Development Priorities

### Immediate Next Steps
1. **Complete Thread Supervisor**: Finish LangGraph workflow implementation
2. **Database Schema**: Complete model definitions and migrations
3. **Agent Integration**: Full workflow orchestration between agents
4. **Error Handling**: Production-ready exception management
5. **Testing Suite**: Comprehensive test coverage for all components

### Architecture Decisions Made
- **PostgreSQL-only**: Simplified persistence without Redis/external dependencies
- **FastAPI**: Modern async web framework with automatic documentation
- **Type Safety**: Comprehensive Pydantic schemas and mypy compliance
- **Docker-first**: Development environment optimized for containers
- **Agent Pattern**: Modular, extensible agent architecture

## Development Notes

- Project uses Python 3.11+ with modern async/await patterns
- All agents must implement BaseAgent interface with proper type annotations
- Configuration follows 12-factor app principles with environment variables
- Database operations use SQLAlchemy 2.0 async patterns
- API follows OpenAPI 3.0 specification with comprehensive documentation
- Development environment includes hot reload and automatic dependency installation