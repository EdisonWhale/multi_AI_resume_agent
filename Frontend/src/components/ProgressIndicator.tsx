import React from 'react'
import { CheckCircle, Circle, AlertCircle } from 'lucide-react'
import clsx from 'clsx'
import { ThreadStage } from '../types/api'

interface Step {
  id: string
  title: string
  description: string
  stage: ThreadStage
}

interface ProgressIndicatorProps {
  currentStage: ThreadStage
  progress: number
  hasError?: boolean
  className?: string
}

export const ProgressIndicator: React.FC<ProgressIndicatorProps> = ({
  currentStage,
  progress,
  hasError = false,
  className
}) => {
  const steps: Step[] = [
    {
      id: 'initialized',
      title: '初始化',
      description: '创建优化会话',
      stage: ThreadStage.INITIALIZED
    },
    {
      id: 'parsing',
      title: '解析简历',
      description: '提取简历内容和结构',
      stage: ThreadStage.PARSING_RESUME
    },
    {
      id: 'analyzing',
      title: '智能分析',
      description: 'AI多维度分析简历',
      stage: ThreadStage.ANALYZING_CONTENT
    },
    {
      id: 'suggestions',
      title: '生成建议',
      description: '制定优化方案',
      stage: ThreadStage.GENERATING_SUGGESTIONS
    },
    {
      id: 'completed',
      title: '完成',
      description: '可以查看结果和导出',
      stage: ThreadStage.COMPLETED
    }
  ]

  const getStepStatus = (step: Step) => {
    if (hasError && step.stage === currentStage) {
      return 'error'
    }
    
    const currentIndex = steps.findIndex(s => s.stage === currentStage)
    const stepIndex = steps.findIndex(s => s.id === step.id)
    
    if (stepIndex < currentIndex) {
      return 'completed'
    } else if (stepIndex === currentIndex) {
      return 'current'
    } else {
      return 'pending'
    }
  }

  return (
    <div className={clsx('w-full', className)}>
      {/* 进度条 */}
      <div className="mb-8">
        <div className="flex items-center justify-between mb-2">
          <span className="text-sm font-medium text-gray-700">
            处理进度
          </span>
          <span className="text-sm text-gray-500">
            {Math.round(progress)}%
          </span>
        </div>
        <div className="w-full bg-gray-200 rounded-full h-2">
          <div
            className={clsx(
              'h-2 rounded-full transition-all duration-500',
              hasError ? 'bg-red-500' : 'bg-primary-600'
            )}
            style={{ width: `${progress}%` }}
          />
        </div>
      </div>

      {/* 步骤指示器 */}
      <div className="space-y-4">
        {steps.map((step, index) => {
          const status = getStepStatus(step)
          const isLast = index === steps.length - 1

          return (
            <div key={step.id} className="relative">
              <div className="flex items-start">
                {/* 步骤图标 */}
                <div className="relative flex items-center justify-center">
                  <div className={clsx(
                    'w-8 h-8 rounded-full flex items-center justify-center',
                    status === 'completed' && 'bg-green-100',
                    status === 'current' && 'bg-primary-100',
                    status === 'error' && 'bg-red-100',
                    status === 'pending' && 'bg-gray-100'
                  )}>
                    {status === 'completed' && (
                      <CheckCircle className="w-5 h-5 text-green-600" />
                    )}
                    {status === 'current' && (
                      <Circle className="w-5 h-5 text-primary-600 animate-pulse" />
                    )}
                    {status === 'error' && (
                      <AlertCircle className="w-5 h-5 text-red-600" />
                    )}
                    {status === 'pending' && (
                      <Circle className="w-5 h-5 text-gray-400" />
                    )}
                  </div>
                  
                  {/* 连接线 */}
                  {!isLast && (
                    <div className={clsx(
                      'absolute top-8 left-1/2 w-0.5 h-6 -ml-px',
                      status === 'completed' ? 'bg-green-300' : 'bg-gray-200'
                    )} />
                  )}
                </div>

                {/* 步骤内容 */}
                <div className="ml-4 flex-1">
                  <h4 className={clsx(
                    'text-sm font-medium',
                    status === 'completed' && 'text-green-900',
                    status === 'current' && 'text-primary-900',
                    status === 'error' && 'text-red-900',
                    status === 'pending' && 'text-gray-500'
                  )}>
                    {step.title}
                  </h4>
                  <p className={clsx(
                    'text-sm mt-1',
                    status === 'completed' && 'text-green-600',
                    status === 'current' && 'text-primary-600',
                    status === 'error' && 'text-red-600',
                    status === 'pending' && 'text-gray-400'
                  )}>
                    {step.description}
                  </p>
                  
                  {status === 'error' && (
                    <p className="text-sm text-red-600 mt-1">
                      处理过程中遇到错误，请重试
                    </p>
                  )}
                </div>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}