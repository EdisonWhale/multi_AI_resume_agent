import React from 'react'
import { Link } from 'react-router-dom'
import { 
  Plus, 
  Clock, 
  CheckCircle, 
  AlertCircle, 
  FileText, 
  TrendingUp,
  Users,
  Activity
} from 'lucide-react'
import clsx from 'clsx'
import { LoadingSpinner } from '../components'
import { useThreadList } from '../hooks'
import { useActions, useErrors } from '../stores'
import type { Thread, ThreadStage } from '../types/api'

export const Dashboard: React.FC = () => {
  // Zustand状态管理
  const actions = useActions()
  const errors = useErrors()
  
  // API Hooks
  const { 
    data: threadsData, 
    isLoading, 
    error 
  } = useThreadList()
  
  // 更新活动时间
  React.useEffect(() => {
    actions.updateLastActivity()
  }, [actions])

  // 计算统计数据
  const stats = React.useMemo(() => {
    if (!threadsData?.threads) {
      return {
        total: 0,
        completed: 0,
        inProgress: 0,
        failed: 0
      }
    }

    const threads = threadsData.threads
    return {
      total: threads.length,
      completed: threads.filter(t => t.current_stage === 'completed').length,
      inProgress: threads.filter(t => 
        t.current_stage !== 'completed' && 
        t.current_stage !== 'failed' && 
        !t.has_errors
      ).length,
      failed: threads.filter(t => t.has_errors).length
    }
  }, [threadsData])

  // 获取状态显示信息
  const getStatusInfo = (thread: Thread) => {
    if (thread.has_errors) {
      return {
        label: '处理失败',
        color: 'text-red-600',
        bgColor: 'bg-red-100',
        icon: AlertCircle
      }
    }

    if (thread.current_stage === 'completed') {
      return {
        label: '已完成',
        color: 'text-green-600',
        bgColor: 'bg-green-100',
        icon: CheckCircle
      }
    }

    return {
      label: '处理中',
      color: 'text-yellow-600',
      bgColor: 'bg-yellow-100',
      icon: Clock
    }
  }

  // 格式化时间
  const formatTime = (dateString: string) => {
    const date = new Date(dateString)
    const now = new Date()
    const diffMs = now.getTime() - date.getTime()
    const diffMins = Math.floor(diffMs / (1000 * 60))
    const diffHours = Math.floor(diffMs / (1000 * 60 * 60))
    const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24))

    if (diffMins < 60) {
      return `${diffMins}分钟前`
    } else if (diffHours < 24) {
      return `${diffHours}小时前`
    } else if (diffDays < 7) {
      return `${diffDays}天前`
    } else {
      return date.toLocaleDateString('zh-CN')
    }
  }

  if (isLoading) {
    return (
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <LoadingSpinner size="lg" text="加载中..." />
      </div>
    )
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* Header */}
      <div className="mb-8">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-gray-900 mb-2">
              数据仪表板
            </h1>
            <p className="text-lg text-gray-600">
              查看您的简历优化历史和统计数据
            </p>
          </div>
          <Link
            to="/upload"
            className="btn-primary px-6 py-3"
          >
            <Plus className="w-5 h-5 mr-2" />
            新建优化
          </Link>
        </div>
      </div>

      {/* 统计卡片 */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        <div className="card">
          <div className="flex items-center">
            <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
              <FileText className="w-5 h-5 text-blue-600" />
            </div>
            <div className="ml-4">
              <p className="text-2xl font-bold text-gray-900">{stats.total}</p>
              <p className="text-sm text-gray-600">总计优化</p>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="flex items-center">
            <div className="w-10 h-10 bg-green-100 rounded-lg flex items-center justify-center">
              <CheckCircle className="w-5 h-5 text-green-600" />
            </div>
            <div className="ml-4">
              <p className="text-2xl font-bold text-gray-900">{stats.completed}</p>
              <p className="text-sm text-gray-600">已完成</p>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="flex items-center">
            <div className="w-10 h-10 bg-yellow-100 rounded-lg flex items-center justify-center">
              <Activity className="w-5 h-5 text-yellow-600" />
            </div>
            <div className="ml-4">
              <p className="text-2xl font-bold text-gray-900">{stats.inProgress}</p>
              <p className="text-sm text-gray-600">处理中</p>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="flex items-center">
            <div className="w-10 h-10 bg-red-100 rounded-lg flex items-center justify-center">
              <AlertCircle className="w-5 h-5 text-red-600" />
            </div>
            <div className="ml-4">
              <p className="text-2xl font-bold text-gray-900">{stats.failed}</p>
              <p className="text-sm text-gray-600">失败</p>
            </div>
          </div>
        </div>
      </div>

      {/* 最近的优化记录 */}
      <div className="card">
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-xl font-semibold text-gray-900">
            最近的优化记录
          </h2>
          {threadsData && threadsData.total > threadsData.threads.length && (
            <button className="text-primary-600 hover:text-primary-700 text-sm font-medium">
              查看全部 ({threadsData.total})
            </button>
          )}
        </div>

        {(error || errors.api) ? (
          <div className="text-center py-8">
            <AlertCircle className="w-12 h-12 text-red-500 mx-auto mb-4" />
            <h3 className="text-lg font-semibold text-gray-900 mb-2">
              加载失败
            </h3>
            <p className="text-gray-600">
              {errors.api || error?.message}
            </p>
            {errors.api && (
              <button 
                onClick={() => actions.clearError('api')}
                className="text-primary-600 underline text-sm mt-2"
              >
                清除错误
              </button>
            )}
          </div>
        ) : !threadsData?.threads || threadsData.threads.length === 0 ? (
          <div className="text-center py-12">
            <FileText className="w-16 h-16 text-gray-300 mx-auto mb-4" />
            <h3 className="text-lg font-semibold text-gray-900 mb-2">
              还没有优化记录
            </h3>
            <p className="text-gray-600 mb-6">
              开始上传您的第一份简历进行AI优化
            </p>
            <Link
              to="/upload"
              className="btn-primary"
            >
              <Plus className="w-4 h-4 mr-2" />
              开始优化
            </Link>
          </div>
        ) : (
          <div className="space-y-4">
            {threadsData.threads.map((thread) => {
              const statusInfo = getStatusInfo(thread)
              const StatusIcon = statusInfo.icon

              return (
                <div
                  key={thread.thread_id}
                  className="border border-gray-200 rounded-lg p-4 hover:border-gray-300 transition-colors"
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center space-x-4">
                      {/* 状态图标 */}
                      <div className={clsx(
                        'w-10 h-10 rounded-lg flex items-center justify-center',
                        statusInfo.bgColor
                      )}>
                        <StatusIcon className={clsx('w-5 h-5', statusInfo.color)} />
                      </div>

                      {/* 基本信息 */}
                      <div>
                        <div className="flex items-center space-x-3">
                          <h3 className="font-medium text-gray-900">
                            简历优化 #{thread.thread_id.slice(-8)}
                          </h3>
                          <span className={clsx(
                            'px-2 py-1 rounded-full text-xs font-medium',
                            statusInfo.bgColor,
                            statusInfo.color
                          )}>
                            {statusInfo.label}
                          </span>
                        </div>
                        <div className="flex items-center space-x-4 mt-1">
                          <p className="text-sm text-gray-600">
                            创建于 {formatTime(thread.created_at)}
                          </p>
                          {thread.progress_percentage > 0 && (
                            <p className="text-sm text-gray-600">
                              进度: {Math.round(thread.progress_percentage)}%
                            </p>
                          )}
                          <p className="text-sm text-gray-600">
                            消息: {thread.message_count}
                          </p>
                        </div>
                      </div>
                    </div>

                    {/* 操作按钮 */}
                    <div className="flex items-center space-x-2">
                      {thread.current_stage === 'completed' ? (
                        <>
                          <Link
                            to={`/results/${thread.thread_id}`}
                            className="btn-outline px-3 py-2 text-sm"
                          >
                            查看结果
                          </Link>
                          <Link
                            to={`/chat/${thread.thread_id}`}
                            className="btn-primary px-3 py-2 text-sm"
                          >
                            查看对话
                          </Link>
                        </>
                      ) : thread.has_errors ? (
                        <Link
                          to={`/chat/${thread.thread_id}`}
                          className="btn-outline px-3 py-2 text-sm"
                        >
                          查看错误
                        </Link>
                      ) : (
                        <Link
                          to={`/chat/${thread.thread_id}`}
                          className="btn-primary px-3 py-2 text-sm"
                        >
                          继续对话
                        </Link>
                      )}
                    </div>
                  </div>

                  {/* 进度条 */}
                  {!thread.has_errors && thread.current_stage !== 'completed' && (
                    <div className="mt-4">
                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div
                          className="bg-primary-600 h-2 rounded-full transition-all duration-300"
                          style={{ width: `${thread.progress_percentage}%` }}
                        />
                      </div>
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        )}
      </div>

      {/* 快速操作 */}
      <div className="mt-8 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        <Link
          to="/upload"
          className="card hover:border-primary-200 transition-colors cursor-pointer"
        >
          <div className="text-center py-6">
            <div className="w-12 h-12 bg-primary-100 rounded-lg flex items-center justify-center mx-auto mb-4">
              <Plus className="w-6 h-6 text-primary-600" />
            </div>
            <h3 className="font-medium text-gray-900 mb-2">新建优化</h3>
            <p className="text-sm text-gray-600">
              上传新的简历文件开始优化
            </p>
          </div>
        </Link>

        <div className="card">
          <div className="text-center py-6">
            <div className="w-12 h-12 bg-green-100 rounded-lg flex items-center justify-center mx-auto mb-4">
              <TrendingUp className="w-6 h-6 text-green-600" />
            </div>
            <h3 className="font-medium text-gray-900 mb-2">优化建议</h3>
            <p className="text-sm text-gray-600">
              查看AI生成的优化建议汇总
            </p>
          </div>
        </div>

        <div className="card">
          <div className="text-center py-6">
            <div className="w-12 h-12 bg-blue-100 rounded-lg flex items-center justify-center mx-auto mb-4">
              <Users className="w-6 h-6 text-blue-600" />
            </div>
            <h3 className="font-medium text-gray-900 mb-2">帮助中心</h3>
            <p className="text-sm text-gray-600">
              获取使用指南和常见问题解答
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}