import axios, { AxiosInstance, AxiosError } from 'axios'
import type {
  Thread,
  ThreadCreateRequest,
  ThreadChatRequest,
  ThreadConfirmRequest,
  ThreadResponse,
  ThreadChatResponse,
  ThreadStatusResponse,
  ThreadListResponse,
  FileUploadResponse,
  SupportedFileTypes,
  APIError,
  ExportFormat
} from '../types/api'

class ResumeAPIService {
  private client: AxiosInstance

    constructor(baseURL: string = '/api/v1') {
    // Auto-detect API URL based on environment
    if (typeof window !== 'undefined') {
      const isDevelopment = window.location.hostname === 'localhost'
      const backendPort = '8000'
      
      if (isDevelopment && !baseURL.startsWith('http')) {
        // In development, check if backend is directly accessible
        baseURL = `/api/v1`  // Use Vite proxy by default
      }
    }
    
    this.client = axios.create({
      baseURL,
      timeout: 120000, // 2 minutes for AI processing
      headers: {
        'Content-Type': 'application/json',
      },
    })

    // 响应拦截器处理错误
    this.client.interceptors.response.use(
      (response) => response,
      (error: AxiosError<APIError>) => {
        return Promise.reject(this.handleError(error))
      }
    )
  }

  private handleError(error: AxiosError<APIError>): Error {
    if (error.response?.data?.error) {
      const apiError = error.response.data.error
      return new Error(`${apiError.type}: ${apiError.message}`)
    }
    
    if (error.code === 'ECONNABORTED') {
      return new Error('请求超时，请检查网络连接')
    }
    
    if (error.response?.status === 404) {
      return new Error('请求的资源不存在')
    }
    
    if (error.response?.status === 500) {
      return new Error('服务器内部错误，请稍后重试')
    }
    
    return new Error(error.message || '网络请求失败')
  }

  // ================== Thread API ==================

  /**
   * 创建新的对话线程
   */
  async createThread(request: ThreadCreateRequest): Promise<ThreadResponse> {
    const response = await this.client.post<ThreadResponse>('/threads', request)
    return response.data
  }

  /**
   * 获取用户的所有线程
   */
  async listThreads(userId: string = 'default_user', page: number = 1, perPage: number = 20): Promise<ThreadListResponse> {
    const response = await this.client.get<ThreadListResponse>('/threads', {
      params: { user_id: userId, page, per_page: perPage }
    })
    return response.data
  }

  /**
   * 获取线程状态和详情
   */
  async getThreadStatus(threadId: string): Promise<ThreadStatusResponse> {
    const response = await this.client.get<ThreadStatusResponse>(`/threads/${threadId}`)
    return response.data
  }

  /**
   * 向线程发送消息
   */
  async sendMessage(threadId: string, request: ThreadChatRequest): Promise<ThreadChatResponse> {
    console.log('🔥 API.sendMessage called:', {
      threadId,
      message: request.message,
      hasAttachments: !!(request.attachments && request.attachments.length > 0),
      attachmentCount: request.attachments?.length || 0,
      attachments: request.attachments?.map(f => ({ name: f.name, size: f.size, type: f.type }))
    })
    
    // 检查是否有文件附件
    const hasFiles = request.attachments && request.attachments.length > 0
    
    if (hasFiles) {
      console.log('📎 Processing files for FormData upload...')
      
      // Enhanced FormData processing with validation
      const formData = new FormData()
      formData.append('message', request.message)
      
      if (request.command_hint) {
        formData.append('command_hint', request.command_hint)
      }
      
      if (request.metadata) {
        formData.append('metadata', JSON.stringify(request.metadata))
      }
      
      // Enhanced file handling with validation
      let validFileCount = 0
      request.attachments!.forEach((file, index) => {
        console.log(`📎 Processing file ${index}:`, {
          name: file.name,
          size: file.size,
          type: file.type,
          lastModified: file.lastModified
        })
        
        if (file.size > 0 && file.name && file.name.trim() !== '') {
          formData.append('attachments', file, file.name)
          validFileCount++
          console.log(`✅ Added file ${index} to FormData: ${file.name}`)
        } else {
          console.warn(`⚠️ Skipping invalid file at index ${index}:`, {
            name: file.name,
            size: file.size,
            type: file.type
          })
        }
      })
      
      // Debug logging
      console.log('FormData created with fields:', Array.from(formData.keys()))
      console.log(`Valid file count: ${validFileCount}/${request.attachments!.length}`)
      
      if (validFileCount === 0) {
        throw new Error('No valid files to upload')
      }

      // CRITICAL FIX: Explicitly remove Content-Type to let axios set multipart boundary
      console.log(`🚀 Sending POST request to /threads/${threadId}/chat with FormData...`)
      console.log('FormData contents:', Array.from(formData.entries()).map(([key, value]) => ({
        key,
        value: value instanceof File ? `File: ${value.name} (${value.size} bytes)` : value
      })))
      
      const response = await this.client.post<ThreadChatResponse>(
        `/threads/${threadId}/chat`,
        formData,
        {
          headers: {
            'Content-Type': undefined,  // Remove default JSON Content-Type
          },
        }
      )
      
      console.log('✅ File upload response received:', {
        status: response.status,
        data: response.data
      })
      
      return response.data
    } else {
      // 没有文件时使用 JSON 格式 - omit attachments field entirely
      const jsonRequest = {
        message: request.message,
        command_hint: request.command_hint,
        metadata: request.metadata
        // attachments field omitted - backend expects Optional[List], undefined becomes {}
      }

      const response = await this.client.post<ThreadChatResponse>(
        `/threads/${threadId}/chat`,
        jsonRequest,
        {
          headers: {
            'Content-Type': 'application/json',
          },
        }
      )
      return response.data
    }
  }

  /**
   * 确认或拒绝AI操作（Human-in-the-Loop）
   */
  async confirmAction(threadId: string, request: ThreadConfirmRequest): Promise<ThreadChatResponse> {
    const response = await this.client.post<ThreadChatResponse>(
      `/threads/${threadId}/confirm`,
      request
    )
    return response.data
  }

  /**
   * 导出线程结果
   */
  async exportThread(threadId: string, format: ExportFormat = 'json'): Promise<Blob> {
    const response = await this.client.post(
      `/threads/${threadId}/export`,
      null,
      {
        params: { format },
        responseType: 'blob',
      }
    )
    return response.data
  }

  /**
   * 删除线程
   */
  async deleteThread(threadId: string): Promise<void> {
    await this.client.delete(`/threads/${threadId}`)
  }

  // ================== Upload API ==================

  /**
   * 获取支持的文件类型
   */
  async getSupportedFileTypes(): Promise<SupportedFileTypes> {
    const response = await this.client.get<SupportedFileTypes>('/upload/supported-types')
    return response.data
  }

  /**
   * 上传简历文件
   */
  async uploadResume(file: File, autoProcess: boolean = true): Promise<FileUploadResponse> {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('auto_process', autoProcess.toString())

    const response = await this.client.post<FileUploadResponse>(
      '/upload/resume',
      formData,
      {
        // 移除手动设置的 Content-Type，让 axios 自动设置 boundary
        timeout: 60000, // 1分钟超时（文件上传可能较慢）
      }
    )
    return response.data
  }

  /**
   * 上传职位描述文件
   */
  async uploadJobDescription(file: File): Promise<FileUploadResponse> {
    const formData = new FormData()
    formData.append('file', file)

    const response = await this.client.post<FileUploadResponse>(
      '/upload/job-description',
      formData,
      {
        // 移除手动设置的 Content-Type，让 axios 自动设置 boundary
        timeout: 60000, // 1分钟超时
      }
    )
    return response.data
  }

  // ================== Health Check ==================

  /**
   * 健康检查
   */
  async healthCheck(): Promise<{ status: string; version: string; environment: string }> {
    const response = await this.client.get('/health')
    return response.data
  }

  /**
   * 线程服务健康检查
   */
  async threadsHealthCheck(): Promise<any> {
    const response = await this.client.get('/threads/health')
    return response.data
  }

  // ================== Utility Methods ==================

  /**
   * 轮询线程状态直到满足条件
   */
  async pollThreadStatus(
    threadId: string,
    condition: (status: ThreadStatusResponse) => boolean,
    maxAttempts: number = 30,
    interval: number = 2000
  ): Promise<ThreadStatusResponse> {
    for (let attempt = 0; attempt < maxAttempts; attempt++) {
      try {
        const status = await this.getThreadStatus(threadId)
        
        if (condition(status)) {
          return status
        }
        
        // 如果线程失败，停止轮询
        if (status.current_stage === 'failed') {
          throw new Error('线程处理失败')
        }
        
        // 等待指定时间再次查询
        await new Promise(resolve => setTimeout(resolve, interval))
      } catch (error) {
        if (attempt === maxAttempts - 1) {
          throw error
        }
        // 继续尝试
        await new Promise(resolve => setTimeout(resolve, interval))
      }
    }
    
    throw new Error('轮询超时：线程状态未达到预期条件')
  }

  /**
   * 创建线程并发送初始消息（便捷方法）
   */
  async createThreadAndSendMessage(
    request: ThreadCreateRequest & { message: string; files?: File[] }
  ): Promise<{ thread: ThreadResponse; chat: ThreadChatResponse }> {
    const { message, files, ...createRequest } = request
    
    // 1. 创建线程
    const thread = await this.createThread(createRequest)
    
    // 2. 发送消息
    const chat = await this.sendMessage(thread.thread_id, {
      message,
      attachments: files,
    })
    
    return { thread, chat }
  }
}

// 创建全局API实例
export const api = new ResumeAPIService('/api/v1')

// 导出类型，方便其他模块使用
export type { ResumeAPIService }
export default api