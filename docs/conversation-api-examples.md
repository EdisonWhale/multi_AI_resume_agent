# Conversation API Examples

This document provides comprehensive examples of how to use the new conversation-driven Resume AI API.

## Overview

The conversation API enables natural dialogue-based resume optimization with human-in-the-loop interactions, supporting file uploads, real-time status tracking, and approval workflows.

## Base API URL
```
http://localhost:8000/api/v1/conversation
```

## Authentication
Currently using demo mode with user IDs. Production will require JWT authentication.

## Core Workflow Examples

### 1. Starting a Conversation

```bash
curl -X POST "http://localhost:8000/api/v1/conversation/start" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user_123",
    "job_description": "Senior Software Engineer position requiring Python, AWS, and machine learning experience.",
    "user_preferences": {
      "optimization_focus": ["ats_score", "readability"],
      "auto_apply_patches": false
    },
    "workflow_type": "resume_optimization"
  }'
```

**Response:**
```json
{
  "thread_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "started",
  "message": "对话已启动，请上传您的简历文件开始分析",
  "data": {
    "conversation_url": "/conversation/550e8400-e29b-41d4-a716-446655440000",
    "status_url": "/conversation/550e8400-e29b-41d4-a716-446655440000/status"
  }
}
```

### 2. Uploading a Resume File

```bash
curl -X POST "http://localhost:8000/api/v1/conversation/550e8400-e29b-41d4-a716-446655440000/upload" \
  -F "file=@resume.pdf" \
  -F "message=这是我的简历，请帮我分析优化"
```

**Response:**
```json
{
  "message_id": "msg_123",
  "assistant_messages": [
    {
      "id": "asst_001",
      "role": "assistant",
      "content": "已收到您的简历文件。我正在分析您的简历内容...",
      "message_type": "text",
      "timestamp": "2025-01-01T10:00:00Z",
      "requires_user_input": false
    },
    {
      "id": "asst_002", 
      "role": "agent",
      "content": "简历解析完成！发现了以下关键信息：\n- 5年软件开发经验\n- Python, JavaScript, AWS技能\n- 3个项目经验\n\n现在开始ATS匹配分析...",
      "message_type": "analysis",
      "timestamp": "2025-01-01T10:00:30Z",
      "agent_type": "parsing"
    }
  ],
  "conversation_status": "processing",
  "waiting_for_user": false,
  "progress_percentage": 25.0,
  "files_processed": ["resume.pdf"]
}
```

### 3. Checking Conversation Status

```bash
curl -X GET "http://localhost:8000/api/v1/conversation/550e8400-e29b-41d4-a716-446655440000/status"
```

**Response:**
```json
{
  "thread_id": "550e8400-e29b-41d4-a716-446655440000",
  "current_stage": "user_approval",
  "progress_percentage": 75.0,
  "waiting_for_user": true,
  "expected_input": "approval_decision",
  "last_activity": "2025-01-01T10:05:00Z",
  "can_continue": true,
  "recent_messages": [
    {
      "id": "msg_005",
      "role": "agent",
      "content": "基于ATS分析，我建议进行以下优化：\n\n1. 添加关键词 'machine learning' 3次\n2. 优化项目描述增加量化指标\n3. 调整技能部分排序\n\n请确认是否应用这些修改？",
      "message_type": "recommendation",
      "timestamp": "2025-01-01T10:05:00Z",
      "requires_user_input": true,
      "expected_input_type": "approval_decision"
    }
  ],
  "available_actions": ["approve", "reject", "modify", "send_message"]
}
```

### 4. Sending Messages During Conversation

```bash
curl -X POST "http://localhost:8000/api/v1/conversation/550e8400-e29b-41d4-a716-446655440000/message" \
  -H "Content-Type: application/json" \
  -d '{
    "content": "第1和第3个建议很好，但是第2个建议能否更具体一些？",
    "message_type": "text",
    "metadata": {
      "intent": "request_modifications"
    }
  }'
```

**Response:**
```json
{
  "message_id": "msg_006",
  "assistant_messages": [
    {
      "id": "asst_003",
      "role": "assistant", 
      "content": "明白了！让我为第2个建议提供更具体的修改方案：\n\n**项目描述优化建议：**\n\n原文：'开发了用户管理系统'\n建议改为：'设计并开发了服务10万+用户的管理系统，提升了40%的处理效率'\n\n原文：'负责API开发'\n建议改为：'开发了15个RESTful API接口，支持日均100万+请求'\n\n这样的量化描述更能展现您的影响力。您觉得这样的修改如何？",
      "message_type": "recommendation",
      "timestamp": "2025-01-01T10:07:00Z",
      "requires_user_input": true,
      "expected_input_type": "approval_decision"
    }
  ],
  "conversation_status": "user_approval",
  "waiting_for_user": true,
  "expected_input": "approval_decision", 
  "progress_percentage": 75.0,
  "next_actions": ["approve", "reject", "request_more_details"]
}
```

### 5. Approving Changes

```bash
curl -X POST "http://localhost:8000/api/v1/conversation/550e8400-e29b-41d4-a716-446655440000/approve"
```

**Response:**
```json
{
  "message_id": "msg_007",
  "assistant_messages": [
    {
      "id": "asst_004",
      "role": "assistant",
      "content": "✅ 好的，我将应用所有批准的修改。正在更新您的简历...",
      "message_type": "confirmation",
      "timestamp": "2025-01-01T10:08:00Z"
    },
    {
      "id": "asst_005",
      "role": "agent", 
      "content": "修改完成！您的简历已成功优化：\n\n📊 **优化结果：**\n- ATS分数：从72分提升到89分 (+17分)\n- 关键词匹配度：95%\n- 可读性评分：A级\n\n您可以下载更新后的简历，或继续进行其他优化。",
      "message_type": "completion",
      "timestamp": "2025-01-01T10:08:30Z",
      "agent_type": "rewrite",
      "metadata": {
        "ats_score_improvement": 17,
        "keyword_match": 95,
        "readability_grade": "A"
      }
    }
  ],
  "conversation_status": "completed",
  "waiting_for_user": false,
  "progress_percentage": 100.0
}
```

## Advanced Usage Examples

### 6. Rejecting Changes with Reason

```bash
curl -X POST "http://localhost:8000/api/v1/conversation/550e8400-e29b-41d4-a716-446655440000/reject" \
  -H "Content-Type: application/json" \
  -d '{
    "reason": "这些数字看起来太夸张了，请提供更保守的建议"
  }'
```

### 7. Pausing and Resuming Conversations

```bash
# Pause conversation
curl -X POST "http://localhost:8000/api/v1/conversation/550e8400-e29b-41d4-a716-446655440000/pause"

# Resume conversation
curl -X POST "http://localhost:8000/api/v1/conversation/550e8400-e29b-41d4-a716-446655440000/resume"
```

### 8. Getting Message History

```bash
curl -X GET "http://localhost:8000/api/v1/conversation/550e8400-e29b-41d4-a716-446655440000/messages?limit=20&include_system=true"
```

### 9. Listing User Conversations

```bash
curl -X GET "http://localhost:8000/api/v1/conversation/user/user_123/conversations?limit=10&status_filter=active"
```

**Response:**
```json
{
  "conversations": [
    {
      "thread_id": "550e8400-e29b-41d4-a716-446655440000",
      "title": "简历优化对话 - 2025-01-01 10:00",
      "description": "为用户 user_123 创建的简历优化对话",
      "status": "completed",
      "current_stage": "completed",
      "progress_percentage": 100.0,
      "message_count": 12,
      "created_at": "2025-01-01T10:00:00Z",
      "last_activity_at": "2025-01-01T10:08:30Z",
      "completed_at": "2025-01-01T10:08:30Z",
      "duration_minutes": 8.5
    }
  ],
  "total_count": 1,
  "has_more": false
}
```

### 10. Health Check

```bash
curl -X GET "http://localhost:8000/api/v1/conversation/health"
```

## Error Handling Examples

### Common Error Responses

#### 1. File Too Large
```json
{
  "error": {
    "type": "RequestEntityTooLarge",
    "message": "File too large (max 10MB)",
    "request_id": "req_123"
  }
}
```

#### 2. Conversation Not Found
```json
{
  "error": {
    "type": "ConversationError", 
    "code": "THREAD_NOT_FOUND",
    "message": "Conversation not found",
    "request_id": "req_124"
  }
}
```

#### 3. Workflow System Error
```json
{
  "error": {
    "type": "WorkflowSystemError",
    "message": "The conversation system is temporarily unavailable. Please try again later.",
    "request_id": "req_125",
    "suggested_action": "retry_later"
  }
}
```

## WebSocket Integration (Future)

The system is designed to support WebSocket connections for real-time updates:

```javascript
// Future WebSocket integration
const ws = new WebSocket('ws://localhost:8000/api/v1/conversation/550e8400-e29b-41d4-a716-446655440000/ws');

ws.onmessage = function(event) {
  const update = JSON.parse(event.data);
  if (update.type === 'progress_update') {
    console.log(`Progress: ${update.progress_percentage}%`);
  } else if (update.type === 'message') {
    console.log(`New message: ${update.content}`);
  }
};
```

## Best Practices

### 1. Error Handling
Always handle errors gracefully and provide fallback options:

```javascript
async function startConversation(userData) {
  try {
    const response = await fetch('/api/v1/conversation/start', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(userData)
    });
    
    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.error.message);
    }
    
    return await response.json();
  } catch (error) {
    console.error('Failed to start conversation:', error);
    // Implement fallback logic
  }
}
```

### 2. Polling for Status Updates
For long-running operations, poll for status updates:

```javascript
async function pollConversationStatus(threadId, maxAttempts = 30) {
  for (let i = 0; i < maxAttempts; i++) {
    const status = await getConversationStatus(threadId);
    
    if (!status.waiting_for_user) {
      return status;
    }
    
    await new Promise(resolve => setTimeout(resolve, 2000)); // Wait 2 seconds
  }
  throw new Error('Conversation status polling timeout');
}
```

### 3. File Upload with Progress
Handle file uploads with progress tracking:

```javascript
async function uploadResumeWithProgress(threadId, file, onProgress) {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('message', '请分析这份简历');
  
  const xhr = new XMLHttpRequest();
  
  return new Promise((resolve, reject) => {
    xhr.upload.addEventListener('progress', (e) => {
      if (e.lengthComputable) {
        onProgress(Math.round((e.loaded / e.total) * 100));
      }
    });
    
    xhr.addEventListener('load', () => {
      if (xhr.status === 200) {
        resolve(JSON.parse(xhr.responseText));
      } else {
        reject(new Error(`Upload failed: ${xhr.status}`));
      }
    });
    
    xhr.open('POST', `/api/v1/conversation/${threadId}/upload`);
    xhr.send(formData);
  });
}
```

## Integration with Frontend

### React Example Component

```jsx
import React, { useState, useEffect } from 'react';

function ConversationInterface({ userId }) {
  const [conversation, setConversation] = useState(null);
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);

  const startConversation = async (jobDescription) => {
    setIsLoading(true);
    try {
      const response = await fetch('/api/v1/conversation/start', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: userId,
          job_description: jobDescription,
          workflow_type: 'resume_optimization'
        })
      });
      
      const result = await response.json();
      setConversation(result);
    } catch (error) {
      console.error('Failed to start conversation:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const sendMessage = async (content) => {
    if (!conversation) return;
    
    try {
      const response = await fetch(`/api/v1/conversation/${conversation.thread_id}/message`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content, message_type: 'text' })
      });
      
      const result = await response.json();
      setMessages(prev => [...prev, ...result.assistant_messages]);
    } catch (error) {
      console.error('Failed to send message:', error);
    }
  };

  return (
    <div className="conversation-interface">
      {/* UI components for conversation */}
    </div>
  );
}
```

This comprehensive guide covers all major aspects of the conversation API, providing developers with the knowledge needed to integrate the system into their applications.