import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../services/api'
import type {
  ThreadCreateRequest,
  ThreadChatRequest,
  ThreadConfirmRequest,
  ThreadStatusResponse,
  ExportFormat
} from '../types/api'

// 查询线程状态
export const useThreadStatus = (threadId: string | undefined, enabled: boolean = true) => {
  return useQuery({
    queryKey: ['thread', threadId],
    queryFn: () => api.getThreadStatus(threadId!),
    enabled: enabled && !!threadId,
    refetchInterval: 2000, // 每2秒自动刷新
    refetchIntervalInBackground: true,
  })
}

// 查询线程列表
export const useThreadList = (userId: string = 'default_user') => {
  return useQuery({
    queryKey: ['threads', userId],
    queryFn: () => api.listThreads(userId),
    staleTime: 5 * 60 * 1000, // 5分钟
  })
}

// 创建线程
export const useCreateThread = () => {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: (request: ThreadCreateRequest) => api.createThread(request),
    onSuccess: (data) => {
      // 创建成功后更新线程列表缓存
      queryClient.invalidateQueries({ queryKey: ['threads'] })
      
      // 预置线程状态缓存
      queryClient.setQueryData(['thread', data.thread_id], {
        thread_id: data.thread_id,
        current_stage: 'initialized',
        progress_percentage: 0,
        waiting_for_user: true,
        is_interrupted: false,
        has_errors: false,
        recent_messages: [],
        available_actions: ['upload_resume', 'send_message'],
      })
    },
  })
}

// 发送消息
export const useSendMessage = () => {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: ({ threadId, request }: { threadId: string; request: ThreadChatRequest }) =>
      api.sendMessage(threadId, request),
    onSuccess: (data, variables) => {
      // 更新线程状态缓存
      queryClient.invalidateQueries({ queryKey: ['thread', variables.threadId] })
      queryClient.invalidateQueries({ queryKey: ['threads'] })
    },
  })
}

// 确认操作
export const useConfirmAction = () => {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: ({ threadId, request }: { threadId: string; request: ThreadConfirmRequest }) =>
      api.confirmAction(threadId, request),
    onSuccess: (data, variables) => {
      queryClient.invalidateQueries({ queryKey: ['thread', variables.threadId] })
      queryClient.invalidateQueries({ queryKey: ['threads'] })
    },
  })
}

// 导出结果
export const useExportThread = () => {
  return useMutation({
    mutationFn: ({ threadId, format }: { threadId: string; format: ExportFormat }) =>
      api.exportThread(threadId, format),
    onSuccess: (blob, variables) => {
      // 自动下载文件
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `resume_optimized_${variables.threadId}.${variables.format}`
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      URL.revokeObjectURL(url)
    },
  })
}

// 删除线程
export const useDeleteThread = () => {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: (threadId: string) => api.deleteThread(threadId),
    onSuccess: (_, threadId) => {
      // 清除相关缓存
      queryClient.removeQueries({ queryKey: ['thread', threadId] })
      queryClient.invalidateQueries({ queryKey: ['threads'] })
    },
  })
}

// 组合hook：创建线程并发送初始消息
export const useCreateAndSendMessage = () => {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: (request: ThreadCreateRequest & { message: string; files?: File[] }) =>
      api.createThreadAndSendMessage(request),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['threads'] })
      queryClient.setQueryData(['thread', data.thread.thread_id], data.chat)
    },
  })
}

// 轮询直到线程完成或失败
export const usePollUntilComplete = () => {
  return useMutation({
    mutationFn: (threadId: string) =>
      api.pollThreadStatus(
        threadId,
        (status) => 
          status.current_stage === 'completed' || 
          status.current_stage === 'failed' ||
          !status.waiting_for_user,
        30, // 最多30次尝试
        2000 // 每2秒查询一次
      ),
  })
}