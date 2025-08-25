# Resume AI - AI-Powered Resume Optimization Platform

An intelligent resume optimization platform with multi-agent architecture for ATS (Applicant Tracking System) optimization and job matching. The system features a simplified architecture with FastAPI and specialized agents for resume analysis and enhancement.

## 🚀 Current Features

- **FastAPI Architecture**: Modern async web framework with automatic OpenAPI documentation
- **Multi-Agent System**: Specialized agents for different aspects of resume processing
- **Document Processing**: Support for PDF, DOCX, TXT with text extraction
- **ATS Analysis**: Keyword matching, structure assessment, and gap identification  
- **Resume Enhancement**: Bullet point optimization and quantification
- **JSON Resume Standard**: Structured data representation following JSON Resume schema
- **PostgreSQL Database**: Robust data persistence with SQLAlchemy ORM
- **Docker Support**: Complete containerized development environment
- **Observability**: Structured logging and comprehensive error handling

## 🏗️ Architecture

```
[Client] → [FastAPI] → [Agents] → [PostgreSQL]
```

### Current Implementation
```
API Request → Route Handler → Agent Selection → LLM Processing → Structured Response
                                   |
                    ┌──────────────┼──────────────┐
                    v              v              v
              [Parsing Agent]  [ATS Agent]  [HR Agent]
             (Content extract) (Job match)  (Review analysis)
                    |              |              |
                    v              v              v
              [Structured Data] [ATS Score] [Assessment]
```

### Current Agents

- **Parsing Agent**: Document content extraction and structure analysis
- **ATS Agent**: Job description matching with keyword analysis and scoring
- **HR Agent**: Resume analysis from HR perspective with strengths/concerns
- **Rewrite Agent**: Resume optimization with bullet point enhancement
- **Fact-check Agent**: Validation of claims and consistency checking

### Tech Stack

- **API**: FastAPI with async support, automatic OpenAPI documentation  
- **Database**: PostgreSQL with SQLAlchemy ORM and async support
- **LLM**: OpenAI GPT-5 with Responses API for structured output and advanced error handling
- **Processing**: Document parsing with unstructured library and PyMuPDF
- **Observability**: Structured logging with request tracing

### AI Integration

- **OpenAI GPT-5**: Latest language model with enhanced reasoning capabilities
- **Responses API**: Modern OpenAI API with structured output and improved reliability
- **Rate Limiting**: Built-in request management and cost optimization
- **Token Management**: Intelligent token usage tracking and cost estimation
- **Error Handling**: Comprehensive retry logic and fallback mechanisms

## 🛠️ Quick Start

### Prerequisites

- **Docker & Docker Compose**: For containerized development
- **Python 3.11+**: If running without Docker
- **OpenAI API Key**: For full AI functionality (optional for testing)

### Quick Setup with Docker

1. **Clone and configure**:
   ```bash
   git clone <repository>
   cd Resume
   
   # Copy environment template
   cp .env.example .env
   # Edit .env and add your OPENAI_API_KEY (optional for testing)
   ```

2. **Start services**:
   ```bash
   # Start PostgreSQL and API containers
   docker-compose up -d
   
   # Check service health
   curl http://localhost:8000/health
   ```

3. **Access services**:
   - **API**: http://localhost:8000
   - **API Documentation**: http://localhost:8000/docs
   - **Database Admin**: http://localhost:8080 (user: postgres, password: password)

### Local Development (without Docker)

```bash
# 1. Setup environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -e ".[dev]"

# 3. Set up PostgreSQL database
# You'll need a running PostgreSQL instance
# Update DATABASE_URL in .env

# 4. Start the application
python start.py
# or
uvicorn src.resume_ai.api.app:app --reload
```

### Using the Quick Start Script

The project includes a convenient start script:

```bash
# Basic start (checks requirements and starts server)
python start.py

# Development mode with auto-reload
python start.py --dev

# Custom port
python start.py --port 8080

# Check requirements only
python start.py --check-only
```

## 📋 Usage

### API Endpoints

#### Core Endpoints
- `GET /health` - Health check endpoint
- `GET /docs` - Interactive API documentation (Swagger UI)  
- `GET /redoc` - Alternative API documentation

#### Current API Routes
- **Thread Management**: `/threads/` - Thread-based dialogue system (v1.2 architecture)
- **File Upload**: `/upload/` - Document upload and processing
- **Workflow**: `/workflow/` - Processing workflow management (deprecated - replaced by threads)

### Testing the Demo

The project includes a comprehensive demo system:

```bash
# Run the demo (simulated functionality)
python demo.py

# Interactive demo mode  
python demo.py --interactive

# Performance benchmark
python demo.py --benchmark
```

### Example API Usage

#### Health Check
```bash
curl http://localhost:8000/health
```

#### API Documentation
Visit http://localhost:8000/docs for interactive Swagger documentation

## 🧪 Testing

### Test Scripts

The project includes several test scripts to validate functionality:

```bash
# Test end-to-end workflow
python src/resume_ai/tests/test_end_to_end.py

# Test OpenAI integration
python src/resume_ai/tests/test_openai_integration.py
```

## 🔧 Development

### Docker Commands

```bash
# Start all services
docker-compose up -d

# View service logs  
docker-compose logs -f api

# Access API container shell
docker-compose exec api bash

# Stop services
docker-compose down

# Rebuild images
docker-compose build --no-cache
```

### Code Quality Tools

The project includes comprehensive tooling defined in `pyproject.toml`:

```bash
# Code formatting
black src/

# Import sorting  
isort src/

# Type checking
mypy src/

# Linting
flake8 src/

# Security scanning
bandit -r src/
```

## 📊 Project Status

### Current Implementation Status

✅ **Completed Components:**
- FastAPI application with health endpoints
- PostgreSQL database integration with SQLAlchemy
- Multi-agent architecture with specialized agents
- OpenAI GPT-5 integration with Responses API
- Document processing pipeline (PDF, DOCX, TXT)
- Thread-based API structure with LangGraph
- Docker development environment
- Comprehensive configuration management
- Demo system with simulated workflows
- Rate limiting and token management

🚧 **In Development:**
- Complete LangGraph thread supervisor implementation
- Full agent orchestration with streaming
- Database models and migrations
- Frontend interface integration
- Real-time processing capabilities

⏳ **Planned Features:**
- Authentication system
- Advanced ATS scoring
- Real-time processing
- Export functionality
- Production deployment

## ⚙️ Configuration

### Environment Variables

Key configuration options available in `.env`:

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

# Processing Limits
MAX_FILE_SIZE_MB=10
PROCESSING_SUPPORTED_FILE_TYPES=pdf,docx,txt

# Thread System (In Development)
LANGGRAPH_CHECKPOINTER=postgres
LANGGRAPH_STORE_TYPE=postgres
```

## 📁 Project Structure

```
Resume/
├── src/
│   └── resume_ai/
│       ├── agents/          # AI agents (parsing, ATS, HR, rewrite, factcheck)
│       ├── api/             # FastAPI routes and application
│       ├── core/            # Core utilities (config, logging, exceptions)
│       ├── models/          # Database models
│       ├── schemas/         # Pydantic schemas  
│       ├── services/        # Business logic services
│       ├── workflows/       # LangGraph workflows (in development)
│       └── tests/           # Test files
├── docker-compose.yml       # Container orchestration
├── pyproject.toml          # Project configuration and dependencies
├── start.py                # Quick start script
├── demo.py                 # Demonstration script
└── .env.example            # Environment template
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes and test thoroughly
4. Run code quality checks:
   ```bash
   black src/
   isort src/ 
   flake8 src/
   mypy src/
   ```
5. Commit with a descriptive message
6. Push to your branch and create a Pull Request

### Development Guidelines

- Follow PEP 8 style guidelines
- Add type hints for all functions
- Write comprehensive tests for new features  
- Update documentation as needed
- Ensure Docker environment works correctly

## 📄 License

MIT License - see LICENSE file for details.

## 🆘 Support & Getting Help

- **GitHub Issues**: For bug reports and feature requests
- **API Documentation**: http://localhost:8000/docs when running locally
- **Demo Script**: Run `python demo.py` to see simulated functionality
- **Start Script**: Use `python start.py --help` for setup assistance

## 🛣️ Roadmap

### Current Priority
- [ ] Complete LangGraph thread supervisor with GPT-5 streaming
- [ ] Finish database models and migrations
- [ ] Implement full agent orchestration with Responses API
- [ ] Enhance real-time processing capabilities

### Future Enhancements
- [ ] Frontend web interface
- [ ] Authentication and user management
- [ ] Advanced ATS scoring with semantic analysis
- [ ] Real-time processing with WebSocket support
- [ ] Export to multiple formats (PDF, DOCX)
- [ ] Multi-language support