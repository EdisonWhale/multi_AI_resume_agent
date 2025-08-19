"""Results page displaying optimization results and recommendations."""

from typing import Dict, Any, List, Optional
import streamlit as st
import json

from core.logging import get_logger
from core.state import state_manager
from config.settings import get_settings
from services.api_client import get_api_client
from components.error_boundary import render_error_message
from utils.formatters import format_score, format_percentage, format_json_preview

logger = get_logger(__name__)
settings = get_settings()
api_client = get_api_client()


def render() -> None:
    """Render the results page."""
    
    # Get current workflow
    current_workflow_id = state_manager.get_value('workflow', 'current_workflow_id')
    
    if not current_workflow_id:
        render_no_results_message()
        return
    
    # Get workflow data
    workflows = state_manager.get_value('workflow', 'workflows', {})
    workflow_data = workflows.get(current_workflow_id, {})
    
    if not workflow_data:
        render_workflow_not_found(current_workflow_id)
        return
    
    # Check if workflow is completed
    if workflow_data.get('status') != 'completed':
        render_workflow_not_completed(workflow_data)
        return
    
    # Render results content
    render_results_header(workflow_data)
    render_overall_score(workflow_data)
    render_detailed_analysis(workflow_data)
    render_optimization_suggestions(workflow_data)
    render_export_options(workflow_data)


def render_no_results_message() -> None:
    """Render message when no results are available."""
    
    st.warning("🚫 当前没有可查看的结果")
    
    st.markdown("""
    请先完成简历优化流程才能查看结果。
    
    **步骤：**
    1. 上传简历文件
    2. 等待AI分析完成
    3. 查看优化建议
    """)
    
    if st.button("📤 前往文件上传", type="primary"):
        state_manager.set_value('app', 'current_page', 'upload')
        st.rerun()


def render_workflow_not_found(workflow_id: str) -> None:
    """Render message when workflow is not found.
    
    Args:
        workflow_id: Workflow identifier
    """
    
    render_error_message(
        "工作流未找到",
        f"无法找到工作流 {workflow_id[:8]}...",
        error_type="error"
    )


def render_workflow_not_completed(workflow_data: Dict[str, Any]) -> None:
    """Render message when workflow is not completed.
    
    Args:
        workflow_data: Workflow data dictionary
    """
    
    status = workflow_data.get('status', 'unknown')
    progress = workflow_data.get('progress_percentage', 0.0)
    
    st.info(f"⏳ 工作流正在执行中 ({progress:.1f}%)")
    
    st.markdown(f"""
    **当前状态：** {status}  
    **完成进度：** {progress:.1f}%
    
    请等待分析完成后再查看结果。
    """)
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("🔄 检查进度"):
            st.rerun()
    
    with col2:
        if st.button("👀 查看工作流"):
            state_manager.set_value('app', 'current_page', 'workflow')
            st.rerun()


def render_results_header(workflow_data: Dict[str, Any]) -> None:
    """Render results page header.
    
    Args:
        workflow_data: Workflow data dictionary
    """
    
    st.markdown("# 📊 优化结果")
    
    # File information
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric(
            "原始文件",
            workflow_data.get('filename', 'Unknown'),
            help="上传的简历文件名"
        )
    
    with col2:
        completed_at = workflow_data.get('completed_at', '未知')
        st.metric(
            "完成时间",
            completed_at,
            help="分析完成时间"
        )
    
    with col3:
        workflow_id = workflow_data.get('workflow_id', 'Unknown')
        st.metric(
            "工作流ID",
            f"{workflow_id[:8]}...",
            help="用于跟踪和调试"
        )


def render_overall_score(workflow_data: Dict[str, Any]) -> None:
    """Render overall optimization scores.
    
    Args:
        workflow_data: Workflow data dictionary
    """
    
    st.markdown("## 🎯 总体评分")
    
    # Mock data - in real implementation, this would come from API
    scores = {
        'overall_score': 78.5,
        'ats_score': 72.0,
        'keyword_match': 68.5,
        'format_score': 85.0,
        'content_quality': 80.0,
        'hr_rating': 75.0
    }
    
    # Overall score display
    col1, col2, col3 = st.columns([2, 3, 2])
    
    with col2:
        st.markdown(f"""
        <div style="text-align: center; padding: 30px; border: 2px solid #4CAF50; border-radius: 10px; background-color: #f9f9f9;">
            <h1 style="color: #4CAF50; margin: 0; font-size: 48px;">{scores['overall_score']:.1f}</h1>
            <h3 style="color: #666; margin: 10px 0;">总体评分</h3>
            <p style="color: #888; margin: 0;">满分 100 分</p>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Detailed scores
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric(
            "🎯 ATS兼容性",
            f"{scores['ats_score']:.1f}/100",
            delta=f"{scores['ats_score'] - 70:.1f}",
            help="简历在ATS系统中的表现"
        )
        
        st.metric(
            "📝 关键词匹配",
            format_percentage(scores['keyword_match']),
            delta=f"{scores['keyword_match'] - 60:.1f}%",
            help="与目标职位的关键词匹配度"
        )
    
    with col2:
        st.metric(
            "📄 格式得分",
            f"{scores['format_score']:.1f}/100",
            delta=f"{scores['format_score'] - 80:.1f}",
            help="简历格式和结构评分"
        )
        
        st.metric(
            "✨ 内容质量",
            f"{scores['content_quality']:.1f}/100",
            delta=f"{scores['content_quality'] - 75:.1f}",
            help="简历内容的质量和表达"
        )
    
    with col3:
        st.metric(
            "👥 HR评级",
            f"{scores['hr_rating']:.1f}/100",
            delta=f"{scores['hr_rating'] - 70:.1f}",
            help="HR专业人员的评估"
        )


def render_detailed_analysis(workflow_data: Dict[str, Any]) -> None:
    """Render detailed analysis results.
    
    Args:
        workflow_data: Workflow data dictionary
    """
    
    st.markdown("## 🔍 详细分析")
    
    # Create tabs for different analysis sections
    tab1, tab2, tab3, tab4 = st.tabs(["ATS分析", "HR审查", "内容分析", "格式检查"])
    
    with tab1:
        render_ats_analysis()
    
    with tab2:
        render_hr_analysis()
    
    with tab3:
        render_content_analysis()
    
    with tab4:
        render_format_analysis()


def render_ats_analysis() -> None:
    """Render ATS analysis results."""
    
    st.markdown("### 🎯 ATS兼容性分析")
    
    # Mock ATS analysis data
    ats_data = {
        'keyword_density': 15,
        'missing_keywords': ['Python', 'Machine Learning', 'API Design'],
        'format_issues': ['缺少联系方式', '技能部分格式不规范'],
        'recommendations': [
            '在技能部分添加"Python"关键词',
            '在项目经验中突出"Machine Learning"相关内容',
            '优化联系方式格式，确保ATS系统能正确识别'
        ]
    }
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("**关键词分析**")
        st.metric("关键词密度", f"{ats_data['keyword_density']}个")
        
        if ats_data['missing_keywords']:
            st.markdown("**缺失关键词：**")
            for keyword in ats_data['missing_keywords']:
                st.markdown(f"- {keyword}")
    
    with col2:
        st.markdown("**格式问题**")
        if ats_data['format_issues']:
            for issue in ats_data['format_issues']:
                st.warning(f"⚠️ {issue}")
        else:
            st.success("✅ 未发现格式问题")
    
    st.markdown("**改进建议：**")
    for i, rec in enumerate(ats_data['recommendations'], 1):
        st.markdown(f"{i}. {rec}")


def render_hr_analysis() -> None:
    """Render HR analysis results."""
    
    st.markdown("### 👥 HR专业评估")
    
    # Mock HR analysis data
    hr_data = {
        'strengths': [
            '工作经验丰富，有明确的职业发展轨迹',
            '技术技能全面，涵盖前后端开发',
            '有团队管理和项目领导经验'
        ],
        'weaknesses': [
            '缺少具体的项目成果和数据',
            '部分工作经历描述过于简略',
            '缺少持续学习和技能提升的体现'
        ],
        'hire_probability': 75,
        'interview_topics': [
            '详细介绍最具挑战性的项目',
            '团队管理经验和leadership style',
            '对新技术的学习态度和能力'
        ]
    }
    
    # Hire probability
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.metric(
            "录用概率",
            format_percentage(hr_data['hire_probability']),
            help="基于当前简历内容的初步评估"
        )
    
    with col2:
        if hr_data['hire_probability'] >= 80:
            st.success("🎉 录用概率很高！")
        elif hr_data['hire_probability'] >= 60:
            st.info("👍 录用概率中等，有优化空间")
        else:
            st.warning("⚠️ 录用概率较低，需要重点优化")
    
    # Strengths and weaknesses
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("**✅ 优势**")
        for strength in hr_data['strengths']:
            st.success(f"• {strength}")
    
    with col2:
        st.markdown("**⚠️ 改进点**")
        for weakness in hr_data['weaknesses']:
            st.warning(f"• {weakness}")
    
    # Interview topics
    st.markdown("**💬 可能的面试话题**")
    for topic in hr_data['interview_topics']:
        st.info(f"🗣️ {topic}")


def render_content_analysis() -> None:
    """Render content analysis results."""
    
    st.markdown("### 📝 内容质量分析")
    
    # Mock content analysis
    content_data = {
        'word_count': 245,
        'sections_found': ['联系方式', '工作经验', '教育背景', '技能'],
        'missing_sections': ['项目经验', '个人总结'],
        'quantification_score': 40,
        'action_verbs_count': 12,
        'technical_terms': 18
    }
    
    # Metrics
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("字数统计", content_data['word_count'])
        st.metric("动作动词", f"{content_data['action_verbs_count']}个")
    
    with col2:
        st.metric("量化程度", format_percentage(content_data['quantification_score']))
        st.metric("技术术语", f"{content_data['technical_terms']}个")
    
    with col3:
        st.metric("包含章节", f"{len(content_data['sections_found'])}个")
        st.metric("缺失章节", f"{len(content_data['missing_sections'])}个")
    
    # Sections analysis
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("**✅ 已包含章节**")
        for section in content_data['sections_found']:
            st.success(f"• {section}")
    
    with col2:
        st.markdown("**⚠️ 建议添加**")
        for section in content_data['missing_sections']:
            st.warning(f"• {section}")


def render_format_analysis() -> None:
    """Render format analysis results."""
    
    st.markdown("### 📄 格式规范检查")
    
    # Mock format analysis
    format_data = {
        'font_consistency': True,
        'spacing_issues': False,
        'bullet_points': True,
        'contact_info': True,
        'date_format': False,
        'length_appropriate': True,
        'issues': [
            '日期格式不统一，建议使用"YYYY-MM"格式',
            '部分段落间距不一致'
        ]
    }
    
    # Format checklist
    checks = [
        ('字体一致性', format_data['font_consistency']),
        ('间距规范', not format_data['spacing_issues']),
        ('项目符号', format_data['bullet_points']),
        ('联系信息', format_data['contact_info']),
        ('日期格式', format_data['date_format']),
        ('长度适当', format_data['length_appropriate'])
    ]
    
    col1, col2 = st.columns(2)
    
    for i, (check_name, passed) in enumerate(checks):
        col = col1 if i % 2 == 0 else col2
        
        with col:
            if passed:
                st.success(f"✅ {check_name}")
            else:
                st.error(f"❌ {check_name}")
    
    # Format issues
    if format_data['issues']:
        st.markdown("**🔧 格式问题和建议**")
        for issue in format_data['issues']:
            st.warning(f"⚠️ {issue}")


def render_optimization_suggestions(workflow_data: Dict[str, Any]) -> None:
    """Render optimization suggestions.
    
    Args:
        workflow_data: Workflow data dictionary
    """
    
    st.markdown("## ✨ 优化建议")
    
    # Mock optimization suggestions
    suggestions = [
        {
            'category': '关键词优化',
            'priority': 'high',
            'items': [
                '在工作经验中添加"Python"关键词3-5次',
                '突出"Machine Learning"项目经验',
                '在技能部分明确列出"API设计"能力'
            ]
        },
        {
            'category': '内容增强',
            'priority': 'medium',
            'items': [
                '为每个工作经历添加具体的量化成果',
                '增加个人项目或开源贡献描述',
                '完善教育背景，包括相关课程或GPA'
            ]
        },
        {
            'category': '格式调整',
            'priority': 'low',
            'items': [
                '统一日期格式为"YYYY-MM"',
                '调整段落间距保持一致',
                '确保联系方式格式规范'
            ]
        }
    ]
    
    for suggestion in suggestions:
        priority_color = {
            'high': 'red',
            'medium': 'orange', 
            'low': 'green'
        }.get(suggestion['priority'], 'gray')
        
        priority_text = {
            'high': '高优先级',
            'medium': '中优先级',
            'low': '低优先级'
        }.get(suggestion['priority'], '未知')
        
        with st.expander(f"{suggestion['category']} - {priority_text}"):
            st.markdown(f"**优先级：** :{priority_color}[{priority_text}]")
            
            for item in suggestion['items']:
                st.markdown(f"• {item}")


def render_export_options(workflow_data: Dict[str, Any]) -> None:
    """Render export options.
    
    Args:
        workflow_data: Workflow data dictionary
    """
    
    st.markdown("## 📥 导出选项")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("📊 导出分析报告", type="primary"):
            export_analysis_report(workflow_data)
    
    with col2:
        if st.button("📄 导出优化建议"):
            export_suggestions(workflow_data)
    
    with col3:
        if st.button("📋 导出原始数据"):
            export_raw_data(workflow_data)


def export_analysis_report(workflow_data: Dict[str, Any]) -> None:
    """Export analysis report.
    
    Args:
        workflow_data: Workflow data dictionary
    """
    
    st.success("✅ 分析报告导出功能开发中...")


def export_suggestions(workflow_data: Dict[str, Any]) -> None:
    """Export optimization suggestions.
    
    Args:
        workflow_data: Workflow data dictionary
    """
    
    st.success("✅ 优化建议导出功能开发中...")


def export_raw_data(workflow_data: Dict[str, Any]) -> None:
    """Export raw analysis data.
    
    Args:
        workflow_data: Workflow data dictionary
    """
    
    st.success("✅ 原始数据导出功能开发中...")


if __name__ == "__main__":
    render()