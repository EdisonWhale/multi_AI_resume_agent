import React, { useCallback, useState } from 'react'
import { useDropzone } from 'react-dropzone'
import { Upload, File, X, CheckCircle, AlertCircle } from 'lucide-react'
import clsx from 'clsx'

interface FileUploadProps {
  onFileSelect: (file: File) => void
  onFileRemove?: () => void
  acceptedTypes: string[]
  maxSizeMB: number
  title: string
  description: string
  selectedFile?: File | null
  isUploading?: boolean
  uploadProgress?: number
  error?: string
}

export const FileUpload: React.FC<FileUploadProps> = ({
  onFileSelect,
  onFileRemove,
  acceptedTypes,
  maxSizeMB,
  title,
  description,
  selectedFile,
  isUploading = false,
  uploadProgress = 0,
  error
}) => {
  const [dragError, setDragError] = useState<string | null>(null)

  // 验证文件
  const validateFile = useCallback((file: File): { isValid: boolean; error?: string } => {
    // 检查文件类型
    const fileExtension = file.name.split('.').pop()?.toLowerCase()
    if (!fileExtension || !acceptedTypes.includes(fileExtension)) {
      return {
        isValid: false,
        error: `不支持的文件类型：${fileExtension}。支持的格式：${acceptedTypes.join(', ')}`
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
  }, [acceptedTypes, maxSizeMB])

  const onDrop = useCallback((acceptedFiles: File[], rejectedFiles: any[]) => {
    setDragError(null)
    
    if (rejectedFiles.length > 0) {
      setDragError('文件被拒绝，请检查文件格式和大小')
      return
    }

    if (acceptedFiles.length > 0) {
      const file = acceptedFiles[0]
      const validation = validateFile(file)
      
      if (!validation.isValid) {
        setDragError(validation.error || '文件验证失败')
        return
      }

      onFileSelect(file)
    }
  }, [onFileSelect, validateFile])

  const { getRootProps, getInputProps, isDragActive, isDragReject } = useDropzone({
    onDrop,
    accept: acceptedTypes.reduce((acc, type) => {
      // Map file extensions to proper MIME types
      const mimeTypeMap: Record<string, string> = {
        'pdf': 'application/pdf',
        'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'doc': 'application/msword',
        'txt': 'text/plain',
        'rtf': 'application/rtf'
      }
      
      const mimeType = mimeTypeMap[type.toLowerCase()]
      if (mimeType) {
        acc[mimeType] = []
      }
      return acc
    }, {} as Record<string, string[]>),
    maxSize: maxSizeMB * 1024 * 1024,
    multiple: false
  })

  const formatFileSize = (bytes: number): string => {
    if (bytes === 0) return '0 B'
    const k = 1024
    const sizes = ['B', 'KB', 'MB', 'GB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
  }

  const displayError = error || dragError

  return (
    <div className="w-full">
      {!selectedFile ? (
        // 文件上传区域
        <div
          {...getRootProps()}
          className={clsx(
            'border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition-colors',
            isDragActive && !isDragReject && 'border-primary-500 bg-primary-50',
            isDragReject && 'border-red-500 bg-red-50',
            !isDragActive && !displayError && 'border-gray-300 hover:border-gray-400',
            displayError && 'border-red-500 bg-red-50'
          )}
        >
          <input {...getInputProps()} />
          
          <div className="flex flex-col items-center space-y-4">
            <div className={clsx(
              'w-16 h-16 rounded-full flex items-center justify-center',
              isDragActive && !isDragReject && 'bg-primary-100',
              isDragReject && 'bg-red-100',
              !isDragActive && !displayError && 'bg-gray-100',
              displayError && 'bg-red-100'
            )}>
              <Upload className={clsx(
                'w-8 h-8',
                isDragActive && !isDragReject && 'text-primary-600',
                isDragReject && 'text-red-600',
                !isDragActive && !displayError && 'text-gray-600',
                displayError && 'text-red-600'
              )} />
            </div>
            
            <div>
              <h3 className="text-lg font-semibold text-gray-900 mb-2">
                {title}
              </h3>
              <p className="text-gray-600 mb-4">
                {description}
              </p>
              
              {isDragActive ? (
                <p className="text-primary-600 font-medium">
                  松开鼠标上传文件
                </p>
              ) : (
                <div className="space-y-2">
                  <p className="text-gray-500">
                    拖拽文件到这里，或者{' '}
                    <span className="text-primary-600 font-medium">点击选择文件</span>
                  </p>
                  <p className="text-sm text-gray-400">
                    支持格式：{acceptedTypes.join(', ')} | 最大 {maxSizeMB}MB
                  </p>
                </div>
              )}
            </div>
          </div>
        </div>
      ) : (
        // 文件已选择状态
        <div className="border border-gray-200 rounded-lg p-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-primary-100 rounded-lg flex items-center justify-center">
                <File className="w-5 h-5 text-primary-600" />
              </div>
              <div>
                <p className="font-medium text-gray-900">{selectedFile.name}</p>
                <p className="text-sm text-gray-500">
                  {formatFileSize(selectedFile.size)}
                </p>
              </div>
            </div>
            
            {!isUploading && onFileRemove && (
              <button
                onClick={onFileRemove}
                className="p-1 text-gray-400 hover:text-gray-600 rounded"
              >
                <X className="w-5 h-5" />
              </button>
            )}
          </div>
          
          {/* 上传进度 */}
          {isUploading && (
            <div className="mt-4">
              <div className="flex items-center justify-between mb-2">
                <span className="text-sm text-gray-600">上传中...</span>
                <span className="text-sm text-gray-600">{uploadProgress}%</span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-2">
                <div
                  className="bg-primary-600 h-2 rounded-full transition-all duration-300"
                  style={{ width: `${uploadProgress}%` }}
                />
              </div>
            </div>
          )}
        </div>
      )}
      
      {/* 错误提示 */}
      {displayError && (
        <div className="mt-4 p-3 bg-red-50 border border-red-200 rounded-lg">
          <div className="flex items-center space-x-2">
            <AlertCircle className="w-5 h-5 text-red-600" />
            <p className="text-sm text-red-600">{displayError}</p>
          </div>
        </div>
      )}
    </div>
  )
}