import React from 'react'
import { useNavigate } from 'react-router-dom'
import { FileText, Briefcase, ArrowRight, AlertCircle } from 'lucide-react'
import clsx from 'clsx'
import { FileUpload, LoadingSpinner } from '../components'
import { useCreateThread } from '../hooks'
import { useUpload, useErrors, useActions } from '../stores'

export const Upload: React.FC = () => {
  const navigate = useNavigate()
  
  // Zustand状态管理
  const uploadState = useUpload()
  const errors = useErrors()
  const actions = useActions()
  
  // API Hooks
  const createThread = useCreateThread()

  // 处理简历文件选择
  const handleResumeSelect = (file: File) => {
    actions.setResumeFile(file)
    actions.clearError('upload')
  }

  // 处理职位描述文件选择
  const handleJobDescriptionSelect = (file: File) => {
    actions.setJobDescriptionFile(file)
    actions.clearError('upload')
  }

  // 移除文件
  const handleRemoveFile = (type: 'resume' | 'job') => {
    if (type === 'resume') {
      actions.setResumeFile(null)
      actions.updateUploadProgress('resume', 0)
    } else {
      actions.setJobDescriptionFile(null)
      actions.updateUploadProgress('jobDescription', 0)
    }
  }

  // 开始处理
  const handleStartProcessing = async () => {
    if (!uploadState.resumeFile) {
      actions.setError('upload', '请先上传简历文件')
      return
    }

    actions.setUploading(true)
    actions.clearErrors()

    try {
      // 准备职位描述
      let jobDescription = uploadState.jobDescriptionText.trim()
      if (uploadState.jobDescriptionFile) {
        jobDescription = `[上传的职位描述文件: ${uploadState.jobDescriptionFile.name}]`
      }

      // 创建线程
      const result = await createThread.mutateAsync({
        user_id: 'default_user',
        initial_message: '请帮我优化这份简历',
        job_description: jobDescription || undefined,
        resume_file: uploadState.resumeFile,
        job_description_file: uploadState.jobDescriptionFile || undefined,
        job_description_text: uploadState.jobDescriptionText || undefined
      })

      // 导航到聊天页面
      navigate(`/chat/${result.thread_id}`)
      
    } catch (error) {
      console.error('处理失败:', error)
      actions.setError('upload', '处理失败，请重试')
    } finally {
      actions.setUploading(false)
    }
  }

  if (loadingTypes) {
    return (
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <LoadingSpinner size="lg" text="加载中..." />
      </div>
    )
  }

  const isProcessing = createThread.isPending || uploadState.isUploading
  const canStart = uploadState.resumeFile && !isProcessing
  const error = createThread.error || errors.upload

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* Header */}
      <div className="text-center mb-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-4">
          上传简历文件
        </h1>
        <p className="text-lg text-gray-600 max-w-2xl mx-auto">
          上传您的简历文件，可选择性地提供目标职位描述，我们的AI将为您提供专业的优化建议
        </p>
      </div>

      <div className="space-y-8">
        {/* 简历上传 */}
        <div className="card">
          <div className="flex items-center space-x-3 mb-6">
            <div className="w-8 h-8 bg-primary-100 rounded-lg flex items-center justify-center">
              <FileText className="w-5 h-5 text-primary-600" />
            </div>
            <div>
              <h2 className="text-xl font-semibold text-gray-900">
                上传简历 <span className="text-red-500">*</span>
              </h2>
              <p className="text-gray-600">请上传您需要优化的简历文件</p>
            </div>
          </div>
          
          <FileUpload
            onFileSelect={handleResumeSelect}
            onFileRemove={() => handleRemoveFile('resume')}
            acceptedTypes={['pdf', 'docx', 'txt']}
            maxSizeMB={10}
            title="选择简历文件"
            description="支持PDF、DOCX、TXT格式"
            selectedFile={uploadState.resumeFile}
            isUploading={isProcessing}
            uploadProgress={uploadState.uploadProgress.resume}
          />
        </div>

        {/* 职位描述 */}
        <div className="card">
          <div className="flex items-center space-x-3 mb-6">
            <div className="w-8 h-8 bg-green-100 rounded-lg flex items-center justify-center">
              <Briefcase className="w-5 h-5 text-green-600" />
            </div>
            <div>
              <h2 className="text-xl font-semibold text-gray-900">
                目标职位信息 <span className="text-gray-400">(可选)</span>
              </h2>
              <p className="text-gray-600">提供目标职位描述可以获得更精准的优化建议</p>
            </div>
          </div>

          <div className="space-y-4">
            {/* 文本输入 */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                粘贴职位描述
              </label>
              <textarea
                value={uploadState.jobDescriptionText}
                onChange={(e) => actions.setJobDescriptionText(e.target.value)}
                placeholder="请粘贴目标职位的描述信息，包括职位要求、技能需求等..."
                className="textarea w-full h-32"
                disabled={isProcessing}
              />
            </div>

            <div className="flex items-center space-x-4">
              <div className="flex-1 h-px bg-gray-200" />
              <span className="text-sm text-gray-500">或者</span>
              <div className="flex-1 h-px bg-gray-200" />
            </div>

            {/* 文件上传 */}
            <FileUpload
              onFileSelect={handleJobDescriptionSelect}
              onFileRemove={() => handleRemoveFile('job')}
              acceptedTypes={['pdf', 'docx', 'txt']}
              maxSizeMB={10}
              title="上传职位描述文件"
              description="包含职位要求的文档"
              selectedFile={uploadState.jobDescriptionFile}
              isUploading={isProcessing}
              uploadProgress={uploadState.uploadProgress.jobDescription}
            />
          </div>
        </div>

        {/* 错误提示 */}
        {error && (
          <div className="card bg-red-50 border-red-200">
            <div className="flex items-center space-x-3">
              <AlertCircle className="w-5 h-5 text-red-600" />
              <div>
                <h3 className="text-sm font-medium text-red-800">处理失败</h3>
                <p className="text-sm text-red-600 mt-1">
                  {typeof error === 'string' ? error : error?.message}
                </p>
              </div>
            </div>
          </div>
        )}

        {/* 开始按钮 */}
        <div className="text-center">
          <button
            onClick={handleStartProcessing}
            disabled={!canStart}
            className={clsx(
              'btn px-8 py-4 text-lg font-semibold',
              canStart
                ? 'btn-primary'
                : 'bg-gray-300 text-gray-500 cursor-not-allowed'
            )}
          >
            {isProcessing ? (
              <div className="flex items-center space-x-2">
                <LoadingSpinner size="sm" />
                <span>处理中...</span>
              </div>
            ) : (
              <div className="flex items-center space-x-2">
                <span>开始AI优化</span>
                <ArrowRight className="w-5 h-5" />
              </div>
            )}
          </button>
          
          {!uploadState.resumeFile && (
            <p className="text-sm text-gray-500 mt-2">
              请先上传简历文件
            </p>
          )}
        </div>
      </div>
    </div>
  )
}