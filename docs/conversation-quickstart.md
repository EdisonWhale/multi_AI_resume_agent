# Conversation API Quick Start

Get started with the Resume AI conversation system in 5 minutes.

## Prerequisites

- Resume AI application running on `http://localhost:8000`
- A resume file (PDF, DOCX, or TXT)
- Basic knowledge of REST APIs

## Step 1: Start a Conversation

```bash
curl -X POST "http://localhost:8000/api/v1/conversation/start" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "demo_user",
    "job_description": "Software Engineer with Python and AWS experience",
    "workflow_type": "resume_optimization"
  }'
```

✅ **Expected Result:** You'll receive a `thread_id` to use in subsequent requests.

## Step 2: Upload Your Resume

```bash
curl -X POST "http://localhost:8000/api/v1/conversation/YOUR_THREAD_ID/upload" \
  -F "file=@your_resume.pdf" \
  -F "message=Please analyze my resume"
```

✅ **Expected Result:** The system begins analyzing your resume automatically.

## Step 3: Check Progress

```bash
curl -X GET "http://localhost:8000/api/v1/conversation/YOUR_THREAD_ID/status"
```

✅ **Expected Result:** Current progress and any pending actions.

## Step 4: Interact with Recommendations

When the system provides recommendations, you can:

**Approve all changes:**
```bash
curl -X POST "http://localhost:8000/api/v1/conversation/YOUR_THREAD_ID/approve"
```

**Send a custom message:**
```bash
curl -X POST "http://localhost:8000/api/v1/conversation/YOUR_THREAD_ID/message" \
  -H "Content-Type: application/json" \
  -d '{"content": "Please make the improvements more conservative"}'
```

## Complete Example Workflow

```bash
#!/bin/bash

# 1. Start conversation
THREAD_ID=$(curl -s -X POST "http://localhost:8000/api/v1/conversation/start" \
  -H "Content-Type: application/json" \
  -d '{"user_id": "demo_user", "job_description": "Senior Developer Role"}' | \
  jq -r '.thread_id')

echo "Started conversation: $THREAD_ID"

# 2. Upload resume
curl -X POST "http://localhost:8000/api/v1/conversation/$THREAD_ID/upload" \
  -F "file=@resume.pdf" \
  -F "message=Optimize my resume"

# 3. Wait and check status
sleep 5
curl -X GET "http://localhost:8000/api/v1/conversation/$THREAD_ID/status"

# 4. Approve recommendations
curl -X POST "http://localhost:8000/api/v1/conversation/$THREAD_ID/approve"
```

## Common Response Patterns

### Conversation Started
```json
{
  "thread_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "started",
  "message": "对话已启动，请上传您的简历文件开始分析"
}
```

### Analysis in Progress
```json
{
  "conversation_status": "processing",
  "progress_percentage": 45.0,
  "waiting_for_user": false
}
```

### Waiting for User Decision
```json
{
  "waiting_for_user": true,
  "expected_input": "approval_decision",
  "available_actions": ["approve", "reject", "send_message"]
}
```

### Completed
```json
{
  "conversation_status": "completed",
  "progress_percentage": 100.0,
  "waiting_for_user": false
}
```

## Next Steps

- Read the [full API examples](./conversation-api-examples.md) for advanced usage
- Check the [environment setup guide](./environment-setup.md) for configuration details
- Review the [architecture documentation](./architecture.md) to understand the system

## Need Help?

- Check conversation status with `/status` endpoint
- Use the health check endpoint: `/conversation/health`
- Review error messages for troubleshooting guidance
- All errors include a `request_id` for debugging