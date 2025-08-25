import React, { useState } from 'react'
import { useParams, Link, useNavigate } from 'react-router-dom'
import { 
  Download, 
  ArrowLeft, 
  CheckCircle, 
  AlertTriangle, 
  TrendingUp, 
  Eye,
  FileText
} from 'lucide-react'
import clsx from 'clsx'
import { LoadingSpinner } from '../components'
import { useThreadStatus, useExportThread } from '../hooks'
import { useActions, useErrors } from '../stores'
import type { ThreadStage } from '../types/api'

export const Results: React.FC = () => {
  const { threadId } = useParams<{ threadId: string }>()
  const navigate = useNavigate()
  const [activeTab, setActiveTab] = useState<'overview' | 'comparison' | 'suggestions'>('overview')
  
  // Zustand状态管理
  const actions = useActions()
  const errors = useErrors()
  
  // API Hooks
  const { 
    data: thread, 
    isLoading, 
    error 
  } = useThreadStatus(threadId, !!threadId)
  
  const exportThread = useExportThread()
  
  // 更新活动时间
  React.useEffect(() => {
    actions.updateLastActivity()
  }, [actions])

  // 处理导出
  const handleExport = async (format: 'json' | 'pdf' | 'docx') => {
    if (!threadId) return

    actions.clearError('api')
    actions.updateLastActivity()

    try {
      await exportThread.mutateAsync({ threadId, format })
    } catch (error) {
      console.error('导出失败:', error)
      actions.setError('api', '导出失败，请重试')
    }
  }

  if (isLoading) {
    return (
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <LoadingSpinner size="lg" text="加载结果..." />
      </div>
    )
  }

  if (error || errors.api || !thread) {
    const errorMessage = errors.api || (error as any)?.message || '无法加载结果信息'
    const isThreadNotFound = errorMessage.includes('请求的资源不存在') || errorMessage.includes('404')
    
    return (
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className={clsx(
          "card border-2",
          isThreadNotFound ? "bg-yellow-50 border-yellow-200" : "bg-red-50 border-red-200"
        )}>
          <div className="flex items-center space-x-3">
            <AlertTriangle className={clsx(
              "w-5 h-5", 
              isThreadNotFound ? "text-yellow-600" : "text-red-600"
            )} />
            <div className="flex-1">
              <h3 className={clsx(
                "text-sm font-medium",
                isThreadNotFound ? "text-yellow-800" : "text-red-800"
              )}>
                {isThreadNotFound ? '结果不存在' : '加载失败'}
              </h3>
              <p className={clsx(
                "text-sm mt-1",
                isThreadNotFound ? "text-yellow-600" : "text-red-600"
              )}>
                {isThreadNotFound 
                  ? `线程 ${threadId} 不存在或结果尚未生成` 
                  : errorMessage
                }
              </p>
              {isThreadNotFound ? (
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
              ) : errors.api ? (
                <button 
                  onClick={() => actions.clearError('api')}
                  className="text-xs text-red-500 underline mt-2"
                >
                  清除错误
                </button>
              ) : null}
            </div>
          </div>
        </div>
      </div>
    )
  }

  const isCompleted = thread.current_stage === 'completed'
  const tabs = [
    { id: 'overview', name: '概览', icon: Eye },
    { id: 'comparison', name: '对比', icon: TrendingUp },
    { id: 'suggestions', name: '建议', icon: CheckCircle }
  ]

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* Header */}
      <div className="mb-8">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center space-x-4">
            <Link
              to={`/chat/${threadId}`}
              className="btn-outline px-3 py-2"
            >
              <ArrowLeft className="w-4 h-4 mr-2" />
              返回对话
            </Link>
            <div>
              <h1 className="text-3xl font-bold text-gray-900">
                优化结果
              </h1>
              <p className="text-lg text-gray-600">
                查看AI为您生成的简历优化建议和结果
              </p>
            </div>
          </div>

          {/* 导出按钮 */}
          {isCompleted && (
            <div className="flex space-x-2">
              <button
                onClick={() => handleExport('json')}
                disabled={exportThread.isPending}
                className="btn-outline px-4 py-2"
              >
                <Download className="w-4 h-4 mr-2" />
                JSON
              </button>
              <button
                onClick={() => handleExport('pdf')}
                disabled={exportThread.isPending}
                className="btn-outline px-4 py-2"
              >
                <Download className="w-4 h-4 mr-2" />
                PDF
              </button>
              <button
                onClick={() => handleExport('docx')}
                disabled={exportThread.isPending}
                className="btn-primary px-4 py-2"
              >
                <Download className="w-4 h-4 mr-2" />
                Word
              </button>
            </div>
          )}
        </div>

        {/* 状态指示 */}
        <div className="flex items-center space-x-4">
          <div className={clsx(
            'px-3 py-1 rounded-full text-sm font-medium',
            isCompleted 
              ? 'bg-green-100 text-green-800'
              : thread.has_errors
              ? 'bg-red-100 text-red-800'
              : 'bg-yellow-100 text-yellow-800'
          )}>
            {isCompleted 
              ? '✅ 优化完成'
              : thread.has_errors
              ? '❌ 处理失败'
              : '⏳ 处理中'
            }
          </div>
          <span className="text-sm text-gray-500">
            进度: {Math.round(thread.progress_percentage)}%
          </span>
        </div>
      </div>

      {/* 如果未完成，显示状态信息 */}
      {!isCompleted && (
        <div className="card mb-8">
          <div className="text-center py-8">
            {thread.has_errors ? (
              <div>
                <AlertTriangle className="w-12 h-12 text-red-500 mx-auto mb-4" />
                <h3 className="text-lg font-semibold text-gray-900 mb-2">
                  处理失败
                </h3>
                <p className="text-gray-600 mb-4">
                  {thread.error_details?.last_error || '处理过程中遇到错误'}
                </p>
                <Link
                  to={`/chat/${threadId}`}
                  className="btn-primary"
                >
                  返回对话重试
                </Link>
              </div>
            ) : (
              <div>
                <LoadingSpinner size="lg" />
                <h3 className="text-lg font-semibold text-gray-900 mb-2 mt-4">
                  AI正在处理中
                </h3>
                <p className="text-gray-600 mb-4">
                  当前阶段：{thread.current_stage}
                </p>
                <p className="text-sm text-gray-500">
                  请耐心等待，处理完成后结果将自动显示
                </p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* 完成后显示详细结果 */}
      {isCompleted && (
        <>
          {/* 标签页 */}
          <div className="mb-8">
            <div className="border-b border-gray-200">
              <nav className="-mb-px flex space-x-8">
                {tabs.map((tab) => {
                  const Icon = tab.icon
                  const isActive = activeTab === tab.id
                  
                  return (
                    <button
                      key={tab.id}
                      onClick={() => setActiveTab(tab.id as any)}
                      className={clsx(
                        'group inline-flex items-center py-4 px-1 border-b-2 font-medium text-sm',
                        isActive
                          ? 'border-primary-500 text-primary-600'
                          : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                      )}
                    >
                      <Icon className={clsx(
                        'mr-2 h-5 w-5',
                        isActive ? 'text-primary-500' : 'text-gray-400 group-hover:text-gray-500'
                      )} />
                      {tab.name}
                    </button>
                  )
                })}
              </nav>
            </div>
          </div>

          {/* 标签页内容 */}
          {activeTab === 'overview' && (
            <div className="space-y-6">
              {/* 整体评分 */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div className="card text-center">
                  <div className="text-3xl font-bold text-green-600 mb-2">85%</div>
                  <div className="text-sm text-gray-600">ATS兼容性</div>
                </div>
                <div className="card text-center">
                  <div className="text-3xl font-bold text-blue-600 mb-2">92%</div>
                  <div className="text-sm text-gray-600">内容质量</div>
                </div>
                <div className="card text-center">
                  <div className="text-3xl font-bold text-purple-600 mb-2">78%</div>
                  <div className="text-sm text-gray-600">职位匹配度</div>
                </div>
              </div>

              {/* 关键改进点 */}
              <div className="card">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">
                  关键改进点
                </h3>
                <div className="space-y-3">
                  <div className="flex items-start space-x-3">
                    <CheckCircle className="w-5 h-5 text-green-500 mt-0.5" />
                    <div>
                      <p className="font-medium text-gray-900">技能关键词优化</p>
                      <p className="text-sm text-gray-600">添加了12个相关技能关键词，提升ATS通过率</p>
                    </div>
                  </div>
                  <div className="flex items-start space-x-3">
                    <CheckCircle className="w-5 h-5 text-green-500 mt-0.5" />
                    <div>
                      <p className="font-medium text-gray-900">工作经历量化</p>
                      <p className="text-sm text-gray-600">为8个工作成果添加了具体数据和指标</p>
                    </div>
                  </div>
                  <div className="flex items-start space-x-3">
                    <CheckCircle className="w-5 h-5 text-green-500 mt-0.5" />
                    <div>
                      <p className="font-medium text-gray-900">格式规范化</p>
                      <p className="text-sm text-gray-600">统一了日期格式和段落结构</p>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {activeTab === 'comparison' && (
            <div className="space-y-6">
              <div className="card">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">
                  简历对比
                </h3>
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  <div>
                    <h4 className="font-medium text-gray-900 mb-3">优化前</h4>
                    <div className="bg-gray-50 p-4 rounded-lg text-sm">
                      <p className="text-gray-700">
                        这里显示原始简历的示例内容...
                      </p>
                    </div>
                  </div>
                  <div>
                    <h4 className="font-medium text-gray-900 mb-3">优化后</h4>
                    <div className="bg-green-50 p-4 rounded-lg text-sm">
                      <p className="text-gray-700">
                        这里显示优化后简历的示例内容...
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {activeTab === 'suggestions' && (
            <div className="space-y-6">
              <div className="card">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">
                  详细建议
                </h3>
                <div className="space-y-4">
                  <div className="border-l-4 border-blue-500 pl-4">
                    <h4 className="font-medium text-gray-900">技能部分</h4>
                    <p className="text-sm text-gray-600 mt-1">
                      建议添加React、Node.js、Docker等技术栈关键词，这些在目标职位中被多次提及。
                    </p>
                  </div>
                  <div className="border-l-4 border-green-500 pl-4">
                    <h4 className="font-medium text-gray-900">工作经历</h4>
                    <p className="text-sm text-gray-600 mt-1">
                      建议在项目描述中加入具体的业务影响数据，如"提升系统性能30%"。
                    </p>
                  </div>
                  <div className="border-l-4 border-yellow-500 pl-4">
                    <h4 className="font-medium text-gray-900">格式建议</h4>
                    <p className="text-sm text-gray-600 mt-1">
                      建议统一使用YYYY-MM格式表示时间，确保ATS系统能正确解析。
                    </p>
                  </div>
                </div>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  )
}