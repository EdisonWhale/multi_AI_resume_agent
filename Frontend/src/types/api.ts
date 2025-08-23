// 基础类型定义，对应后端 schemas
export interface Thread {
  thread_id: string
  user_id: string
  current_stage: ThreadStage
  progress_percentage: number
  waiting_for_user: boolean
  expected_input?: string
  is_interrupted: boolean
  interrupt_reason?: string
  created_at: string
  last_activity: string
  message_count: number
  recent_messages: Message[]
  available_actions: string[]
  has_errors: boolean
  error_details?: Record<string, any>
}

export enum ThreadStage {
  INITIALIZED = 'initialized',
  WAITING_FOR_RESUME = 'waiting_for_resume',
  PARSING_RESUME = 'parsing_resume',
  ANALYZING_CONTENT = 'analyzing_content',
  GENERATING_SUGGESTIONS = 'generating_suggestions',
  WAITING_FOR_APPROVAL = 'waiting_for_approval',
  APPLYING_CHANGES = 'applying_changes',
  FINALIZING = 'finalizing',
  COMPLETED = 'completed',
  FAILED = 'failed',
  PAUSED = 'paused'
}

export interface Message {
  id: string
  role: 'user' | 'assistant' | 'supervisor' | 'worker' | 'system'
  content: string
  timestamp: string
  worker_type?: string
  command_type?: string
  attachments: MessageAttachment[]
  requires_user_input: boolean
  expected_input_type?: string
  metadata: Record<string, any>
}

export interface MessageAttachment {
  filename: string
  content_type: string
  size_bytes: number
  content?: ArrayBuffer
  storage_path?: string
  metadata: Record<string, any>
}

// API请求类型
export interface ThreadCreateRequest {
  user_id: string
  initial_message?: string
  job_description?: string
  user_preferences?: Record<string, any>
  workflow_config?: Record<string, any>
}

export interface ThreadChatRequest {
  message: string
  attachments?: File[]
  command_hint?: string
  metadata?: Record<string, any>
}

export interface ThreadConfirmRequest {
  action: 'approve' | 'reject' | 'modify'
  feedback?: string
  modifications?: Record<string, any>
}

// API响应类型
export interface ThreadResponse {
  thread_id: string
  status: string
  message: string
  created_at: string
  data: Record<string, any>
}

export interface ThreadChatResponse {
  thread_id: string
  messages: Message[]
  current_stage: ThreadStage
  waiting_for_user: boolean
  expected_input?: string
  progress_percentage: number
  is_interrupted: boolean
  interrupt_reason?: string
  timestamp: string
  next_actions: string[]
}

export interface ThreadStatusResponse {
  thread_id: string
  user_id: string
  current_stage: ThreadStage
  progress_percentage: number
  waiting_for_user: boolean
  expected_input?: string
  is_interrupted: boolean
  interrupt_reason?: string
  created_at: string
  last_activity: string
  message_count: number
  recent_messages: Message[]
  available_actions: string[]
  has_errors: boolean
  error_details?: Record<string, any>
}

// 文件上传类型
export interface FileUploadResponse {
  file_id: string
  filename: string
  file_size: number
  content_type: string
  status: string
  resume_version_id?: string
  processing_started: boolean
}

export interface SupportedFileTypes {
  supported_types: string[]
  max_file_size_mb: number
}

// 错误类型
export interface APIError {
  error: {
    type: string
    code?: string
    message: string
    details?: Record<string, any>
  }
}

// 导出格式
export type ExportFormat = 'json' | 'pdf' | 'docx'

// 线程列表响应
export interface ThreadListResponse {
  threads: Thread[]
  total: number
  page: number
  per_page: number
}