import { useQuery, useMutation } from '@tanstack/react-query'
import { api } from '../services/api'

// 获取支持的文件类型
export const useSupportedFileTypes = () => {
  return useQuery({
    queryKey: ['supportedFileTypes'],
    queryFn: () => api.getSupportedFileTypes(),
    staleTime: 10 * 60 * 1000, // 10分钟缓存
  })
}

// 上传简历文件
export const useUploadResume = () => {
  return useMutation({
    mutationFn: ({ file, autoProcess = true }: { file: File; autoProcess?: boolean }) =>
      api.uploadResume(file, autoProcess),
  })
}

// 上传职位描述文件
export const useUploadJobDescription = () => {
  return useMutation({
    mutationFn: (file: File) => api.uploadJobDescription(file),
  })
}

// 文件验证工具函数
export const validateFile = (
  file: File,
  supportedTypes: string[],
  maxSizeMB: number
): { isValid: boolean; error?: string } => {
  // 检查文件类型
  const fileExtension = file.name.split('.').pop()?.toLowerCase()
  if (!fileExtension || !supportedTypes.includes(fileExtension)) {
    return {
      isValid: false,
      error: `不支持的文件类型：${fileExtension}。支持的格式：${supportedTypes.join(', ')}`
    }
  }

  // 检查文件大小
  const fileSizeMB = file.size / (1024 * 1024)
  if (fileSizeMB > maxSizeMB) {
    return {
      isValid: false,
      error: `文件过大：${fileSizeMB.toFixed(2)}MB。最大允许：${maxSizeMB}MB`
    }
  }

  return { isValid: true }
}

// 文件上传进度跟踪
export interface UploadProgress {
  loaded: number
  total: number
  percentage: number
}

// 带进度的文件上传hook
export const useUploadWithProgress = () => {
  return useMutation({
    mutationFn: async ({ 
      file, 
      type, 
      onProgress 
    }: { 
      file: File
      type: 'resume' | 'job-description'
      onProgress?: (progress: UploadProgress) => void
    }) => {
      const formData = new FormData()
      formData.append('file', file)

      if (type === 'resume') {
        formData.append('auto_process', 'true')
      }

      // 使用原生fetch来支持上传进度
      return new Promise((resolve, reject) => {
        const xhr = new XMLHttpRequest()
        
        // 监听上传进度
        xhr.upload.addEventListener('progress', (event) => {
          if (event.lengthComputable && onProgress) {
            const progress: UploadProgress = {
              loaded: event.loaded,
              total: event.total,
              percentage: Math.round((event.loaded / event.total) * 100)
            }
            onProgress(progress)
          }
        })

        xhr.addEventListener('load', () => {
          if (xhr.status >= 200 && xhr.status < 300) {
            try {
              const response = JSON.parse(xhr.responseText)
              resolve(response)
            } catch (error) {
              reject(new Error('响应解析失败'))
            }
          } else {
            reject(new Error(`上传失败：${xhr.status}`))
          }
        })

        xhr.addEventListener('error', () => {
          reject(new Error('网络错误'))
        })

        xhr.addEventListener('timeout', () => {
          reject(new Error('上传超时'))
        })

        const endpoint = type === 'resume' ? '/api/upload/resume' : '/api/upload/job-description'
        xhr.open('POST', endpoint)
        xhr.timeout = 60000 // 60秒超时
        xhr.send(formData)
      })
    },
  })
}