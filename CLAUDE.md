# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is an AI-powered resume optimization platform that uses LangGraph for multi-agent orchestration to transform resumes for ATS (Applicant Tracking System) compatibility and job matching.

## Architecture

The system follows a backend-first approach with:

- **Master Agent**: LangGraph orchestrator managing workflow state
- **Specialized Agents**: Parsing, PII/Normalization, ATS Matching, HR Review, Rewrite, Fact-checking, Style/Export
- **Tech Stack**: FastAPI, LangGraph, PostgreSQL, Qdrant (vector DB), Redis, S3
- **LLM Models**: OpenAI GPT models with local model fallback options
- **Observability**: Langfuse for tracing, OpenTelemetry, Sentry for errors

## Core Data Flow

```
Upload → Parse → Normalize → ATS Match → HR Review → Rewrite → Fact Check → Style → Export
```

Each step uses specialized agents with specific responsibilities and JSON schemas for structured data exchange.

## Key Technical Concepts

### JSON Resume Schema
- Uses JSON Resume standard as canonical format
- Maintains mapping between file coordinates and resume sections for UI highlighting
- Version control with PostgreSQL for all resume iterations

### Multi-Agent System
- LangGraph manages stateful workflows with human-in-the-loop capabilities
- Each agent has defined input/output contracts and failure strategies
- Workflow supports pause/resume for user confirmations

### ATS Matching Algorithm
Composite scoring system:
- Keyword coverage (35%): BM25 + exact match with synonyms
- Semantic match (30%): Embedding similarity + reranker
- Quantification (15%): Metrics density detection
- Seniority fit (10%): Experience level matching
- Hard requirements (10%): Must-have skills

### Vector Search
- Qdrant for hybrid search (BM25 + embeddings)
- OpenAI text-embedding-3-large for semantic similarity
- Cross-encoder reranking for precision

## Development Workflow

Since this is a planning-stage project, development commands will be added as implementation progresses.

## Agent Specifications

### Parsing Agent
- **Tools**: Unstructured, PyMuPDF, Tesseract OCR
- **Output**: Structured JSON-Resume with position mapping
- **Handles**: PDF/DOCX/TXT/images

### ATS Matching Agent
- **Purpose**: Explainable scoring with evidence
- **Components**: BM25 baseline + embedding enhancement + reranking
- **Output**: Overall score, subscores, gap analysis, evidence spans

### Rewrite Agent
- **Purpose**: Generate bullet point variants with JSONPatch
- **Constraints**: No fabricated metrics, user confirmation required
- **Output**: 2-3 variants per bullet with keywords/rationale

### Fact-Check Agent
- **Purpose**: Consistency validation and hallucination prevention
- **Methods**: Rule-based checks + LLM verification
- **Flags**: Time conflicts, technical inconsistencies, exaggerated claims

## Data Models

### PostgreSQL Schema
- `users`: User management
- `resumes`: Resume metadata with version tracking
- `resume_versions`: Full JSON resume with source file references
- `patches`: JSONPatch operations for audit trail
- `jobs`: Job description data
- `matches`: ATS analysis results

### API Endpoints
- `POST /upload`: File upload and parsing trigger
- `POST /analyze`: Start complete workflow
- `GET /workflow/{id}/status`: Real-time status and traces
- `POST /resume/{id}/apply_patch`: Apply user-approved changes
- `GET /export/{version_id}`: Generate final documents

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

### Scaling
- Horizontal pod autoscaling for API layer
- StatefulSets for Qdrant
- Rate limiting for LLM calls
- Timeout strategies for long workflows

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