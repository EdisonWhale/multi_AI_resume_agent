import React from 'react'
import { Link } from 'react-router-dom'
import { Upload, MessageSquare, FileText, CheckCircle, ArrowRight } from 'lucide-react'

export const Landing: React.FC = () => {
  const features = [
    {
      icon: Upload,
      title: '智能文档解析',
      description: '支持PDF、DOCX、TXT格式，自动提取简历结构和关键信息'
    },
    {
      icon: MessageSquare,
      title: 'AI对话优化',
      description: '与AI助手对话，获得个性化的简历优化建议和修改方案'
    },
    {
      icon: FileText,
      title: 'ATS兼容性分析',
      description: '分析简历与职位描述的匹配度，提升ATS系统通过率'
    },
    {
      icon: CheckCircle,
      title: '多维度评估',
      description: '从HR视角、技能匹配、内容质量等多个维度全面评估简历'
    }
  ]

  const steps = [
    { step: '1', title: '上传简历', desc: '上传您的简历文件' },
    { step: '2', title: '提供职位信息', desc: '可选：提供目标职位描述' },
    { step: '3', title: 'AI分析优化', desc: '多智能体协同分析' },
    { step: '4', title: '获取结果', desc: '导出优化后的简历' }
  ]

  return (
    <div className="bg-white">
      {/* Hero Section */}
      <div className="relative overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-br from-primary-50 to-white opacity-80" />
        <div className="container section relative">
          <div className="text-center animate-fade-in">
            <h1 className="heading-1 mb-6">
              <span className="bg-gradient-to-r from-primary-600 to-primary-700 bg-clip-text text-transparent">AI驱动</span>的简历优化平台
            </h1>
            <p className="body-large mb-8 max-w-3xl mx-auto">
              使用多智能体技术，从ATS兼容性、HR视角、内容质量等多个维度
              <br />
              为您的简历提供专业的分析和优化建议
            </p>
            <div className="flex flex-col sm:flex-row gap-4 justify-center">
              <Link
                to="/upload"
                className="btn-primary px-8 py-4 text-lg font-semibold hover-lift animate-bounce-subtle"
              >
                开始优化简历
                <ArrowRight className="ml-2 w-5 h-5" />
              </Link>
              <Link
                to="/dashboard"
                className="btn-outline px-8 py-4 text-lg font-semibold hover-lift"
              >
                查看历史记录
              </Link>
            </div>
          </div>
        </div>
      </div>

      {/* Features Section */}
      <div className="section bg-gradient-to-b from-gray-50 to-white">
        <div className="container">
          <div className="text-center mb-12 animate-slide-up">
            <h2 className="heading-2 mb-4">
              强大的AI功能
            </h2>
            <p className="body-large">
              多智能体协同工作，为您提供全方位的简历优化服务
            </p>
          </div>
          
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-8">
            {features.map((feature, index) => {
              const Icon = feature.icon
              return (
                <div 
                  key={index} 
                  className="card-interactive text-center shadow-soft"
                  style={{ animationDelay: `${index * 100}ms` }}
                >
                  <div className="w-14 h-14 bg-gradient-to-br from-primary-100 to-primary-200 rounded-xl flex items-center justify-center mx-auto mb-4 hover-scale">
                    <Icon className="w-7 h-7 text-primary-600" />
                  </div>
                  <h3 className="text-lg font-semibold text-gray-900 mb-3">
                    {feature.title}
                  </h3>
                  <p className="body-small">
                    {feature.description}
                  </p>
                </div>
              )
            })}
          </div>
        </div>
      </div>

      {/* How it works */}
      <div className="section">
        <div className="container">
          <div className="text-center mb-12 animate-slide-up">
            <h2 className="heading-2 mb-4">
              如何使用
            </h2>
            <p className="body-large">
              简单四步，获得专业的简历优化建议
            </p>
          </div>
          
          <div className="grid grid-cols-1 md:grid-cols-4 gap-8 relative">
            {/* Connection lines */}
            <div className="hidden md:block absolute top-6 left-1/4 right-1/4 h-px bg-gradient-to-r from-primary-200 via-primary-300 to-primary-200" />
            
            {steps.map((step, index) => (
              <div 
                key={index} 
                className="text-center relative animate-slide-up"
                style={{ animationDelay: `${index * 150}ms` }}
              >
                <div className="w-14 h-14 bg-gradient-to-r from-primary-600 to-primary-700 text-white rounded-full flex items-center justify-center mx-auto mb-4 text-lg font-bold shadow-lg hover-scale relative z-10">
                  {step.step}
                </div>
                <h3 className="text-lg font-semibold text-gray-900 mb-3">
                  {step.title}
                </h3>
                <p className="body-small">
                  {step.desc}
                </p>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* CTA Section */}
      <div className="bg-gradient-to-r from-primary-600 to-primary-700 section relative overflow-hidden">
        <div className="absolute inset-0 bg-black opacity-10" />
        <div className="container text-center relative">
          <h2 className="heading-2 text-white mb-4">
            准备好优化您的简历了吗？
          </h2>
          <p className="text-xl text-primary-100 mb-8 leading-relaxed">
            立即开始，让AI帮您打造完美简历
          </p>
          <Link
            to="/upload"
            className="inline-flex items-center px-8 py-4 bg-white text-primary-600 text-lg font-semibold rounded-xl hover:bg-gray-50 transition-all duration-200 shadow-lg hover:shadow-xl hover-lift"
          >
            立即开始
            <ArrowRight className="ml-2 w-5 h-5" />
          </Link>
        </div>
      </div>
    </div>
  )
}