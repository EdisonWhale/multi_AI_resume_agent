# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is an AI-powered resume optimization platform that uses LangGraph v0.6 multi-agent orchestration to transform resumes for ATS (Applicant Tracking System) compatibility and job matching. The system features a simplified, conversation-driven v1.2 architecture with PostgreSQL-only persistence and is fully implemented and ready for use.

## Architecture (v1.2 - PostgreSQL-only Implementation)

The system follows the planv1.2.md specification with:

- **ThreadSupervisor**: LangGraph v0.6 Supervisor + Workers pattern with Command routing and HITL support
- **Core Workers**: BulletPolisher (resume optimization), ATS Matcher (job alignment), Document Parser (content extraction)  
- **Tech Stack**: FastAPI, LangGraph v0.6, PostgreSQL-only (PostgresSaver checkpointing + PostgresStore memory)
- **Thread API**: Single conversation entry point via `/threads/{id}/chat` with stateful multi-round conversations
- **LLM Integration**: OpenAI GPT models with intelligent fallback for missing dependencies
- **Observability**: Structured logging with thread context, error handling, and cost tracking

## Core Data Flow (v1.2)

```
User Message → ThreadSupervisor → Command Routing → Worker Execution → Thread Update
```

**Conversation Flow**:
1. User creates thread: `POST /threads/`  
2. User sends messages: `POST /threads/{id}/chat`
3. ThreadSupervisor routes commands to appropriate workers
4. Workers execute tasks and update thread state
5. System responds with results and next steps

**Primary Workers**:
- **BulletPolisher**: Core resume optimization and quantification
- **ATS Matcher**: Job description alignment scoring  
- **Document Parser**: Resume/JD content extraction

## Key Technical Concepts

### JSON Resume Schema
- Uses JSON Resume standard as canonical format
- Maintains mapping between file coordinates and resume sections for UI highlighting
- Version control with PostgreSQL for all resume iterations

### ThreadState Management (v1.2)
- **ThreadState**: TypedDict for LangGraph v0.6 compatibility
- **PostgresSaver**: Thread checkpointing and workflow persistence
- **PostgresStore**: Cross-session memory and user preferences
- **Human-in-the-loop**: `interrupt_before` for user confirmations
- **Command Routing**: Intelligent worker selection based on user intent

### LangGraph v0.6 Integration
- **Supervisor + Workers Pattern**: Single supervisor coordinating specialized workers
- **StateGraph**: Type-safe state management with ThreadState schema
- **PostgreSQL-only**: No external dependencies (Redis/Qdrant removed)
- **Workflow Persistence**: Complete thread history and state saved in database

### Simplified ATS Matching
Basic scoring with room for enhancement:
- **Keyword matching**: Direct text analysis and scoring
- **Content structure**: Resume format and section organization
- **Missing elements**: Gap analysis and recommendations
- **Future enhancement**: Can add embeddings and advanced scoring later

## Development Status

The project is in active development with the following components implemented:

### ✅ Completed (v1.2 Implementation)
- **v1.2 Architecture**: PostgreSQL-only with ThreadSupervisor + Workers pattern
- **Thread API**: Complete `/threads/*` endpoints with ThreadState schema
- **Core Workers**: BulletPolisher, ATS Matcher, and Document Parser agents
- **LangGraph Integration**: v0.6 compatible with PostgresSaver and PostgresStore
- **Database Layer**: PostgreSQL with Alembic migrations for threads and LangGraph
- **Configuration**: PostgreSQL-only settings with graceful dependency fallbacks
- **Docker Setup**: Simplified stack without Redis/Qdrant dependencies
- **Testing Framework**: v1.2 validation tests for core architecture

### 🚧 In Progress
- **LLM Integration**: Full OpenAI integration pending API keys and dependencies
- **Frontend Development**: User interface for thread-based conversations  
- **Production Setup**: Database initialization and deployment scripts
- **Advanced Features**: Enhanced ATS scoring and additional worker capabilities

### ⏳ Planned
- **Authentication System**: JWT implementation and user management
- **Frontend Interface**: User interface for workflow interaction
- **Production Deployment**: Kubernetes manifests and CI/CD pipeline
- **Advanced Analytics**: User engagement and optimization metrics

## Development Workflow

### Available Commands
```bash
# Development environment
make dev          # Start complete development stack
make setup        # Initial development setup
make health       # Check service health

# Code quality
make test         # Run test suite
make lint         # Code linting
make format       # Code formatting
make check        # Complete quality check

# Database operations
make migration    # Create new migration
make migrate      # Apply migrations
make rollback     # Rollback last migration

# Docker operations
make build        # Build Docker images
make logs         # View service logs
make shell        # Access API container shell
```

## v1.2 Worker Specifications

### BulletPolisher Agent (`src/resume_ai/agents/bullet_polisher/`)
- **Status**: ✅ **Core v1.2 requirement implemented**
- **Purpose**: Primary resume optimization and quantification
- **Features**: Impact analysis, keyword integration, STAR method optimization
- **Output**: Polished bullets with metrics, keyword density, improvement recommendations
- **Integration**: Full ThreadSupervisor routing and fallback handling

### ATS Matcher Agent (`src/resume_ai/agents/ats/`)
- **Status**: ✅ **Simplified implementation complete**
- **Purpose**: Job description alignment and scoring
- **Components**: Keyword analysis, structure assessment, gap identification
- **Output**: ATS score, missing keywords, formatting recommendations
- **Enhancement Path**: Ready for embedding-based semantic scoring

### Document Parser Agent (`src/resume_ai/agents/parsing/`)
- **Status**: ✅ **Basic implementation complete**
- **Purpose**: Resume and job description content extraction
- **Handles**: Text content parsing and structure analysis
- **Output**: Structured data extraction with confidence scoring
- **Tools**: Text processing with OCR readiness for future enhancement

## Data Models

### PostgreSQL Schema
- `users`: User management
- `resumes`: Resume metadata with version tracking
- `resume_versions`: Full JSON resume with source file references
- `patches`: JSONPatch operations for audit trail
- `jobs`: Job description data
- `matches`: ATS analysis results

### API Endpoints (v1.2)

**Thread Management**:
- `POST /threads/`: Create new conversation thread
- `GET /threads/`: List user threads with pagination
- `GET /threads/{thread_id}`: Get thread details and message history
- `POST /threads/{thread_id}/chat`: Send message and get AI response
- `DELETE /threads/{thread_id}`: Delete thread and conversation history

**Legacy Support**:
- `POST /conversation/upload`: File upload for conversation processing  
- `POST /conversation/start`: Initialize conversation workflow
- `GET /conversation/{session_id}/status`: Get conversation status

## Security & Privacy

### PII Handling
- Automatic detection using Presidio-style rules
- Optional masking of sensitive information (DOB, SSN, addresses)
- Audit logging for all PII operations

### Data Protection
- User consent for processing and storage
- Option for memory-only processing
- Hashed/masked PII in logs

## Observability

### Tracing Stack
- **Langfuse**: LLM call tracing with prompt/response/cost tracking
- **OpenTelemetry**: Distributed tracing for service calls
- **Sentry**: Error monitoring and crash reporting

### Key Metrics
- Workflow completion rates
- Patch acceptance rates
- ATS score improvements
- User engagement metrics

## Performance Considerations

### Cost Optimization
- Dual model strategy: local models for drafts, cloud models for final generation
- Embedding caching to avoid redundant computations
- Batch processing for high-frequency operations

### Scaling (v1.2)
- Horizontal pod autoscaling for API layer
- PostgreSQL connection pooling and read replicas
- Rate limiting for LLM calls with graceful fallbacks
- Thread-based isolation for improved resource management

## Quality Assurance

### Testing Strategy
- Offline dataset for regression testing (200-1000 resume/JD pairs)
- A/B testing for prompts and model configurations
- Integration tests for full workflow validation
- Unit tests for individual agent functions

### Validation
- Structured JSON output validation for all agents
- Evidence-based decision making
- User confirmation gates for critical changes
- Consistency checks across workflow stages

## Development Notes

- This project is currently in the planning phase as outlined in plan.md
- Implementation will follow the detailed specifications in the plan
- Focus on evidence-based improvements and user trust through transparency
- All LLM agents must return structured JSON following defined schemas