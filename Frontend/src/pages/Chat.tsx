import React, { useState, useRef, useEffect } from 'react'
import { useParams, useNavigate, useLocation } from 'react-router-dom'
import { Send, User, Bot, AlertCircle, CheckCircle, Download } from 'lucide-react'
import clsx from 'clsx'
import { 
  LoadingSpinner, 
  ProgressIndicator 
} from '../components'
import { 
  useThreadStatus, 
  useSendMessage, 
  useConfirmAction, 
  useExportThread 
} from '../hooks'
import { useErrors, useActions } from '../stores'
import type { Message, ThreadStage } from '../types/api'

interface LocationState {
  resumeFile?: File
  jobDescriptionFile?: File
  shouldSendInitialMessage?: boolean
}

export const Chat: React.FC = () => {
  const { threadId } = useParams<{ threadId: string }>()
  const navigate = useNavigate()
  const location = useLocation()
  const locationState = location.state as LocationState
  
  // 状态
  const [messageInput, setMessageInput] = useState('')
  const [autoScroll, setAutoScroll] = useState(true)
  const [initialMessageSent, setInitialMessageSent] = useState(false)
  
  // Zustand状态管理
  const errors = useErrors()
  const actions = useActions()
  
  // Refs
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const messagesContainerRef = useRef<HTMLDivElement>(null)
  
  // API Hooks
  const { 
    data: thread, 
    isLoading, 
    error: threadError 
  } = useThreadStatus(threadId, !!threadId)
  
  const sendMessage = useSendMessage()
  const confirmAction = useConfirmAction()
  const exportThread = useExportThread()

  // 自动滚动到底部
  useEffect(() => {
    if (autoScroll && messagesEndRef.current) {
      messagesEndRef.current.scrollIntoView({ behavior: 'smooth' })
    }
  }, [thread?.recent_messages, autoScroll])

  // 检测用户手动滚动
  useEffect(() => {
    const container = messagesContainerRef.current
    if (!container) return

    const handleScroll = () => {
      const { scrollTop, scrollHeight, clientHeight } = container
      const isAtBottom = Math.abs(scrollHeight - clientHeight - scrollTop) < 10
      setAutoScroll(isAtBottom)
    }

    container.addEventListener('scroll', handleScroll)
    return () => container.removeEventListener('scroll', handleScroll)
  }, [])

  // 处理发送消息
  const handleSendMessage = async () => {
    if (!threadId || !messageInput.trim() || sendMessage.isPending) {
      return
    }

    const message = messageInput.trim()
    setMessageInput('')
    actions.clearError('api')
    actions.updateLastActivity()

    try {
      await sendMessage.mutateAsync({
        threadId,
        request: { message }
      })
    } catch (error) {
      console.error('发送消息失败:', error)
      actions.setError('api', '发送消息失败，请重试')
    }
  }

  // 处理确认操作
  const handleConfirm = async (action: 'approve' | 'reject') => {
    if (!threadId) return

    actions.clearError('api')
    actions.updateLastActivity()

    try {
      await confirmAction.mutateAsync({
        threadId,
        request: { action }
      })
    } catch (error) {
      console.error('确认操作失败:', error)
      actions.setError('api', '确认操作失败，请重试')
    }
  }

  // 处理导出
  const handleExport = async () => {
    if (!threadId) return

    actions.clearError('api')
    actions.updateLastActivity()

    try {
      await exportThread.mutateAsync({
        threadId,
        format: 'json'
      })
    } catch (error) {
      console.error('导出失败:', error)
      actions.setError('api', '导出失败，请重试')
    }
  }

  // 跳转到结果页面
  const handleViewResults = () => {
    if (threadId) {
      navigate(`/results/${threadId}`)
    }
  }

  // 自动发送初始消息（包含文件）
  useEffect(() => {
    console.log('🔍 Auto-message effect triggered:', {
      threadId,
      shouldSendInitialMessage: locationState?.shouldSendInitialMessage,
      hasResumeFile: !!locationState?.resumeFile,
      resumeFileName: locationState?.resumeFile?.name,
      initialMessageSent,
      sendMessagePending: sendMessage.isPending
    })
    
    if (
      threadId && 
      locationState?.shouldSendInitialMessage && 
      locationState?.resumeFile && 
      !initialMessageSent && 
      !sendMessage.isPending
    ) {
      console.log('✅ All conditions met, sending initial message with files...')
      
      const sendInitialMessage = async () => {
        try {
          actions.clearError('api')
          actions.updateLastActivity()
          
          const files: File[] = [locationState.resumeFile!]
          if (locationState.jobDescriptionFile) {
            files.push(locationState.jobDescriptionFile)
            console.log('📎 Including job description file:', locationState.jobDescriptionFile.name)
          }
          
          console.log('🚀 Sending message with attachments:', files.map(f => ({ name: f.name, size: f.size })))
          
          await sendMessage.mutateAsync({
            threadId,
            request: { 
              message: '我上传了简历文件，请帮我进行全面的优化分析',
              attachments: files
            }
          })
          
          console.log('✅ Initial message sent successfully')
          setInitialMessageSent(true)
        } catch (error) {
          console.error('❌ 发送初始消息失败:', error)
          console.error('Error details:', {
            message: error.message,
            stack: error.stack,
            response: error.response?.data
          })
          actions.setError('api', '发送初始消息失败，请重试')
        }
      }
      
      sendInitialMessage()
    } else {
      console.log('⚠️ Conditions not met for auto-message:', {
        missingThreadId: !threadId,
        missingShouldSend: !locationState?.shouldSendInitialMessage,
        missingResumeFile: !locationState?.resumeFile,
        alreadySent: initialMessageSent,
        sendingInProgress: sendMessage.isPending
      })
    }
  }, [threadId, locationState?.shouldSendInitialMessage, locationState?.resumeFile, locationState?.jobDescriptionFile, initialMessageSent, sendMessage.isPending])

  // 渲染消息
  const renderMessage = (message: Message, index: number) => {
    const isUser = message.role === 'user'
    const isSystem = message.role === 'system'
    
    return (
      <div
        key={message.id || index}
        className={clsx(
          'flex mb-6',
          isUser ? 'justify-end' : 'justify-start'
        )}
      >
        {!isUser && (
          <div className="w-8 h-8 rounded-full bg-primary-100 flex items-center justify-center mr-3 flex-shrink-0">
            {isSystem ? (
              <AlertCircle className="w-4 h-4 text-primary-600" />
            ) : (
              <Bot className="w-4 h-4 text-primary-600" />
            )}
          </div>
        )}
        
        <div
          className={clsx(
            'max-w-3xl px-4 py-3 rounded-lg',
            isUser && 'bg-primary-600 text-white',
            !isUser && !isSystem && 'bg-gray-100 text-gray-900',
            isSystem && 'bg-blue-50 text-blue-900'
          )}
        >
          <div className="whitespace-pre-wrap">{message.content}</div>
          
          {message.attachments && message.attachments.length > 0 && (
            <div className="mt-2 text-sm opacity-75">
              📎 {message.attachments.length} 个附件
            </div>
          )}
          
          <div className={clsx(
            'text-xs mt-2 opacity-75',
            isUser ? 'text-primary-100' : 'text-gray-500'
          )}>
            {new Date(message.timestamp).toLocaleTimeString()}
          </div>
        </div>
        
        {isUser && (
          <div className="w-8 h-8 rounded-full bg-gray-200 flex items-center justify-center ml-3 flex-shrink-0">
            <User className="w-4 h-4 text-gray-600" />
          </div>
        )}
      </div>
    )
  }

  if (isLoading) {
    return (
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <LoadingSpinner size="lg" text="加载对话..." />
      </div>
    )
  }

  if (threadError || !thread) {
    const errorMessage = (threadError as any)?.message || '无法加载对话信息'
    const isThreadNotFound = errorMessage.includes('请求的资源不存在') || errorMessage.includes('404')
    
    return (
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className={clsx(
          "card border-2",
          isThreadNotFound ? "bg-yellow-50 border-yellow-200" : "bg-red-50 border-red-200"
        )}>
          <div className="flex items-center space-x-3">
            <AlertCircle className={clsx(
              "w-5 h-5", 
              isThreadNotFound ? "text-yellow-600" : "text-red-600"
            )} />
            <div className="flex-1">
              <h3 className={clsx(
                "text-sm font-medium",
                isThreadNotFound ? "text-yellow-800" : "text-red-800"
              )}>
                {isThreadNotFound ? '对话不存在' : '加载失败'}
              </h3>
              <p className={clsx(
                "text-sm mt-1",
                isThreadNotFound ? "text-yellow-600" : "text-red-600"
              )}>
                {isThreadNotFound 
                  ? `线程 ${threadId} 不存在或已被删除` 
                  : errorMessage
                }
              </p>
              {isThreadNotFound && (
                <div className="mt-3 space-x-2">
                  <button
                    onClick={() => navigate('/')}
                    className="btn-primary text-xs px-3 py-1"
                  >
                    返回首页
                  </button>
                  <button
                    onClick={() => navigate('/threads')}
                    className="btn-outline text-xs px-3 py-1"
                  >
                    查看所有对话
                  </button>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    )
  }

  const isProcessing = thread.current_stage !== 'completed' && 
                      thread.current_stage !== 'failed' && 
                      !thread.waiting_for_user
  const isCompleted = thread.current_stage === 'completed'
  const needsConfirmation = thread.is_interrupted && thread.waiting_for_user

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* 聊天区域 */}
        <div className="lg:col-span-2">
          <div className="card h-full flex flex-col">
            {/* Header */}
            <div className="border-b border-gray-200 p-4">
              <h2 className="text-xl font-semibold text-gray-900">
                AI 对话优化
              </h2>
              <p className="text-sm text-gray-600 mt-1">
                Thread ID: {threadId}
              </p>
            </div>

            {/* Messages */}
            <div 
              ref={messagesContainerRef}
              className="flex-1 p-4 overflow-y-auto"
              style={{ minHeight: '400px', maxHeight: '600px' }}
            >
              {thread.recent_messages && thread.recent_messages.length > 0 ? (
                thread.recent_messages.map((message, index) => 
                  renderMessage(message, index)
                )
              ) : (
                <div className="text-center text-gray-500 mt-8">
                  <Bot className="w-12 h-12 mx-auto mb-4 text-gray-400" />
                  <p>AI助手正在准备中，请稍等...</p>
                </div>
              )}
              
              {/* 正在处理指示器 */}
              {isProcessing && (
                <div className="flex justify-start mb-6">
                  <div className="w-8 h-8 rounded-full bg-primary-100 flex items-center justify-center mr-3">
                    <Bot className="w-4 h-4 text-primary-600" />
                  </div>
                  <div className="bg-gray-100 px-4 py-3 rounded-lg">
                    <LoadingSpinner size="sm" text="AI正在分析中..." />
                  </div>
                </div>
              )}
              
              <div ref={messagesEndRef} />
            </div>

            {/* 确认操作区域 */}
            {needsConfirmation && (
              <div className="border-t border-gray-200 p-4 bg-yellow-50">
                <div className="flex items-center justify-between">
                  <div>
                    <h4 className="text-sm font-medium text-yellow-800">
                      需要您的确认
                    </h4>
                    <p className="text-sm text-yellow-600 mt-1">
                      {thread.interrupt_reason || '请确认是否继续当前操作'}
                    </p>
                  </div>
                  <div className="flex space-x-2">
                    <button
                      onClick={() => handleConfirm('reject')}
                      disabled={confirmAction.isPending}
                      className="btn-outline px-4 py-2 text-sm"
                    >
                      拒绝
                    </button>
                    <button
                      onClick={() => handleConfirm('approve')}
                      disabled={confirmAction.isPending}
                      className="btn-primary px-4 py-2 text-sm"
                    >
                      确认
                    </button>
                  </div>
                </div>
              </div>
            )}

            {/* 输入区域 */}
            <div className="border-t border-gray-200 p-4">
              <div className="flex space-x-2">
                <input
                  type="text"
                  value={messageInput}
                  onChange={(e) => setMessageInput(e.target.value)}
                  onKeyPress={(e) => e.key === 'Enter' && handleSendMessage()}
                  placeholder={
                    isCompleted 
                      ? '对话已完成，可以查看结果或导出文件'
                      : needsConfirmation
                      ? '请先确认上面的操作'
                      : '输入您的消息...'
                  }
                  disabled={sendMessage.isPending || needsConfirmation || isCompleted}
                  className="input flex-1"
                />
                <button
                  onClick={handleSendMessage}
                  disabled={
                    !messageInput.trim() || 
                    sendMessage.isPending || 
                    needsConfirmation || 
                    isCompleted
                  }
                  className="btn-primary px-4 py-2"
                >
                  <Send className="w-4 h-4" />
                </button>
              </div>
            </div>
          </div>
        </div>

        {/* 侧边栏 */}
        <div className="space-y-6">
          {/* 进度指示器 */}
          <div className="card">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">
              处理进度
            </h3>
            <ProgressIndicator
              currentStage={thread.current_stage as ThreadStage}
              progress={thread.progress_percentage}
              hasError={thread.has_errors}
            />
          </div>

          {/* 操作按钮 */}
          <div className="card">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">
              操作
            </h3>
            <div className="space-y-3">
              {isCompleted && (
                <>
                  <button
                    onClick={handleViewResults}
                    className="btn-primary w-full"
                  >
                    <CheckCircle className="w-4 h-4 mr-2" />
                    查看详细结果
                  </button>
                  
                  <button
                    onClick={handleExport}
                    disabled={exportThread.isPending}
                    className="btn-outline w-full"
                  >
                    <Download className="w-4 h-4 mr-2" />
                    {exportThread.isPending ? '导出中...' : '导出结果'}
                  </button>
                </>
              )}
              
              {thread.available_actions && thread.available_actions.length > 0 && (
                <div className="text-sm text-gray-600">
                  <p className="font-medium mb-1">可用操作:</p>
                  <ul className="list-disc list-inside space-y-1">
                    {thread.available_actions.map((action, index) => (
                      <li key={index}>{action}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          </div>

          {/* 错误信息 */}
          {(thread.has_errors && thread.error_details) || errors.api ? (
            <div className="card bg-red-50 border-red-200">
              <h3 className="text-lg font-semibold text-red-800 mb-2">
                错误信息
              </h3>
              <p className="text-sm text-red-600">
                {errors.api || thread.error_details?.last_error || '处理过程中遇到错误'}
              </p>
              {errors.api && (
                <button 
                  onClick={() => actions.clearError('api')}
                  className="text-xs text-red-500 underline mt-2"
                >
                  清除错误
                </button>
              )}
            </div>
          ) : null}
        </div>
      </div>
    </div>
  )
}