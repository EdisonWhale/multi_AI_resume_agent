# v1.2 Usage Guide - Thread-based Conversations

This guide demonstrates how to use the v1.2 Resume AI system with its simplified, conversation-driven architecture.

## Quick Start

### 1. Start the Development Environment

```bash
# Start PostgreSQL-only stack
make dev

# Check service health  
make health

# Run database migrations
make migrate
```

### 2. Test the v1.2 Architecture

```bash
# Test core v1.2 components
python test_v12_simple.py

# Test workflow functionality (requires OpenAI key)
python test_v12_workflow.py
```

## API Usage Examples

### Create a New Thread

```bash
curl -X POST http://localhost:8000/api/v1/threads/ \
  -H "Content-Type: application/json" \
  -d '{
    "job_description": "Senior Python Developer with FastAPI experience",
    "user_preferences": {
      "tone": "professional",
      "industry": "technology"
    },
    "workflow_config": {
      "auto_apply": false
    }
  }'
```

**Response:**
```json
{
  "thread_id": "thread_abc123",
  "status": "active", 
  "created_at": "2024-01-15T10:30:00Z",
  "message": "Thread created successfully. I'm ready to help optimize your resume!"
}
```

### Chat with the AI

```bash
curl -X POST http://localhost:8000/api/v1/threads/thread_abc123/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Please analyze my resume and suggest improvements for keyword optimization"
  }'
```

**Response:**
```json
{
  "response": "I'll help you optimize your resume keywords. First, let me analyze your current resume content...",
  "thread_status": "processing",
  "suggested_actions": [
    "Upload your resume for analysis",
    "Review job description alignment", 
    "Apply keyword optimizations"
  ],
  "next_steps": "Please upload your resume file or paste the content to continue."
}
```

## Worker Commands

The system automatically routes user messages to appropriate workers:

### BulletPolisher Commands
- "optimize my resume bullets"
- "add quantification to my experience"
- "improve impact of my work descriptions"
- "polish my job descriptions"

### ATS Matcher Commands  
- "check ATS compatibility"
- "analyze job description match"
- "find missing keywords"
- "score my resume against this job"

### Document Parser Commands
- "parse this job description"
- "extract content from my resume"
- "analyze document structure"

## Thread State Management

### Get Thread History

```bash
curl -X GET http://localhost:8000/api/v1/threads/thread_abc123
```

**Response:**
```json
{
  "thread_id": "thread_abc123",
  "current_stage": "bullet_polishing",
  "progress_percentage": 45.0,
  "messages": [
    {
      "role": "user",
      "content": "Please optimize my resume bullets",
      "timestamp": "2024-01-15T10:35:00Z"
    },
    {
      "role": "assistant", 
      "content": "I'll help optimize your resume bullets...",
      "worker_type": "bullet_polisher",
      "timestamp": "2024-01-15T10:35:15Z"
    }
  ],
  "worker_states": {
    "bullet_polisher": {
      "status": "active",
      "progress": 0.6,
      "last_activity": "2024-01-15T10:35:15Z"
    }
  }
}
```

### List All Threads

```bash
curl -X GET "http://localhost:8000/api/v1/threads/?limit=10&offset=0"
```

## Configuration

### Required Environment Variables

```bash
# Core database (required)
DATABASE_URL="postgresql+asyncpg://postgres:password@localhost:5432/resume_ai"

# LangGraph settings (required)  
LANGGRAPH_CHECKPOINTER="postgres"
LANGGRAPH_STORE_TYPE="postgres"

# OpenAI (required for full functionality)
OPENAI_API_KEY="your-openai-api-key"
OPENAI_MODEL="gpt-4o"
```

### Optional Settings

```bash
# Application settings
DEBUG=true
LOG_LEVEL="INFO"

# Processing limits
MAX_FILE_SIZE_MB=10
PROCESSING_SUPPORTED_FILE_TYPES="pdf,docx,txt"

# Feature flags
ENABLE_PII_DETECTION=true
ENABLE_FACT_CHECKING=true
```

## Development Workflow

### 1. Make Changes to Workers

```bash
# Edit worker logic
vim src/resume_ai/agents/bullet_polisher/agent.py

# Test changes
python test_v12_workflow.py

# Check for issues
make lint
make check
```

### 2. Update Database Schema

```bash
# Create migration
make migration

# Apply changes
make migrate

# Test migration
python test_v12_simple.py
```

### 3. Add New Worker

1. Create worker directory: `src/resume_ai/agents/new_worker/`
2. Implement `BaseAgent` subclass
3. Add to `ThreadSupervisor` routing logic
4. Update `CommandType` enum in schemas
5. Add tests and documentation

## Troubleshooting

### Common Issues

**Thread creation fails**:
- Check database connection
- Verify PostgreSQL is running
- Run `make migrate` to ensure schema is up-to-date

**Worker execution errors**:  
- Check OpenAI API key configuration
- Review worker logs for specific errors
- Verify LLM service initialization

**Import errors in tests**:
- Install required dependencies: `pip install -e .`
- Check Python path configuration
- Verify all modules can be imported

### Debugging Commands

```bash
# Check service logs
make logs

# Access container shell
make shell

# Run specific tests
python -m pytest tests/test_threads.py -v

# Check database connection
python -c "from src.resume_ai.core.config import settings; print(settings.database.url)"
```

## Next Steps

1. **Add more workers**: Implement additional specialized agents
2. **Enhance BulletPolisher**: Add more sophisticated optimization logic  
3. **Improve ATS scoring**: Add semantic analysis and embedding-based matching
4. **Build frontend**: Create user interface for thread conversations
5. **Add authentication**: Implement user management and session handling

## API Reference

For complete API documentation, see:
- OpenAPI spec: `http://localhost:8000/docs`
- Thread schemas: `src/resume_ai/schemas/threads.py`
- Worker implementations: `src/resume_ai/agents/`
- Configuration options: `src/resume_ai/core/config.py`