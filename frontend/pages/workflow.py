"""Workflow tracking page with real-time progress monitoring."""

import time
from typing import Dict, Any, List
import streamlit as st

from core.logging import get_logger
from core.state import state_manager
from config.settings import get_settings
from models.workflow import StepProgress
from models.api import WorkflowStatus, AgentStatus
from components.error_boundary import render_error_message

logger = get_logger(__name__)
settings = get_settings()


def render() -> None:
    """Render the workflow tracking page."""
    
    # Get current workflow
    current_workflow_id = state_manager.get_value('workflow', 'current_workflow_id')
    
    if not current_workflow_id:
        render_no_workflow_message()
        return
    
    # Get workflow data
    workflows = state_manager.get_value('workflow', 'workflows', {})
    workflow_data = workflows.get(current_workflow_id, {})
    
    if not workflow_data:
        render_workflow_not_found(current_workflow_id)
        return
    
    # Render workflow content
    render_workflow_header(workflow_data)
    render_workflow_progress(workflow_data)
    render_workflow_steps(workflow_data)
    render_workflow_logs(workflow_data)
    
    # Auto-refresh if enabled and workflow is active
    if should_auto_refresh(workflow_data):
        # Update status from backend before refreshing
        update_workflow_status(current_workflow_id)
        time.sleep(5)
        st.rerun()


def render_no_workflow_message() -> None:
    """Render message when no workflow is active."""
    
    st.warning("🚫 当前没有活跃的工作流")
    
    st.markdown("""
    请先上传简历文件来启动AI优化工作流。
    
    **步骤：**
    1. 点击左侧导航的「文件上传」
    2. 选择您的简历文件
    3. 填写目标职位描述（可选）
    4. 点击「开始AI优化」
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
    
    if st.button("🔄 返回文件上传"):
        state_manager.set_value('workflow', 'current_workflow_id', None)
        state_manager.set_value('app', 'current_page', 'upload')
        st.rerun()


def render_workflow_header(workflow_data: Dict[str, Any]) -> None:
    """Render workflow header with basic information.
    
    Args:
        workflow_data: Workflow data dictionary
    """
    
    # Header with file info
    st.markdown(f"""
    ### 📄 {workflow_data.get('filename', 'Unknown File')}
    
    **工作流ID:** `{workflow_data.get('workflow_id', 'Unknown')[:8]}...`  
    **创建时间:** {workflow_data.get('created_at', 'Unknown')}  
    **文件大小:** {format_file_size(workflow_data.get('file_size', 0))}
    """)
    
    # Control buttons
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if st.button("🔄 手动刷新"):
            update_workflow_status(workflow_data.get('workflow_id'))
            st.rerun()
    
    with col2:
        auto_refresh = st.checkbox(
            "自动刷新",
            value=state_manager.get_value('ui', 'auto_refresh', True)
        )
        state_manager.set_value('ui', 'auto_refresh', auto_refresh)
    
    with col3:
        if workflow_data.get('status') == 'running':
            if st.button("⏸️ 暂停"):
                pause_workflow(workflow_data.get('workflow_id'))
                st.rerun()
    
    with col4:
        if workflow_data.get('status') in ['running', 'paused']:
            if st.button("❌ 取消"):
                cancel_workflow(workflow_data.get('workflow_id'))
                st.rerun()


def render_workflow_progress(workflow_data: Dict[str, Any]) -> None:
    """Render overall workflow progress.
    
    Args:
        workflow_data: Workflow data dictionary
    """
    
    # Overall progress section
    st.subheader("📊 总体进度")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        progress = workflow_data.get('progress_percentage', 0.0)
        st.metric("完成进度", f"{progress:.1f}%")
        st.progress(progress / 100.0)
    
    with col2:
        status = workflow_data.get('status', 'unknown')
        status_info = get_status_info(status)
        st.metric("当前状态", f"{status_info['icon']} {status_info['label']}")
    
    with col3:
        current_agent = workflow_data.get('current_agent', 'none')
        agent_info = get_agent_info(current_agent)
        st.metric("当前步骤", f"{agent_info['icon']} {agent_info['label']}")
    
    # Progress timeline
    if workflow_data.get('status') != 'pending':
        render_progress_timeline(workflow_data)


def render_progress_timeline(workflow_data: Dict[str, Any]) -> None:
    """Render progress timeline.
    
    Args:
        workflow_data: Workflow data dictionary
    """
    
    st.markdown("**进度时间线**")
    
    # Calculate elapsed time
    created_at = workflow_data.get('created_at')
    current_time = time.strftime("%Y-%m-%d %H:%M:%S")
    
    # This would calculate actual elapsed time in a real implementation
    elapsed_time = "计算中..."
    
    # Estimated completion time
    progress = workflow_data.get('progress_percentage', 0.0)
    if progress > 0:
        # Simple estimation based on current progress
        estimated_total = 5  # minutes
        estimated_remaining = max(0, estimated_total * (100 - progress) / 100)
        estimated_completion = f"约 {estimated_remaining:.1f} 分钟"
    else:
        estimated_completion = "计算中..."
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.write(f"**已用时间:** {elapsed_time}")
    
    with col2:
        st.write(f"**预计完成:** {estimated_completion}")


def render_workflow_steps(workflow_data: Dict[str, Any]) -> None:
    """Render detailed workflow steps.
    
    Args:
        workflow_data: Workflow data dictionary
    """
    
    st.subheader("🔧 详细步骤")
    
    # Define workflow steps
    steps = get_workflow_steps()
    current_agent = workflow_data.get('current_agent', 'none')
    
    # Render each step
    for i, step in enumerate(steps):
        render_step_card(step, i, current_agent, workflow_data)


def render_step_card(
    step: Dict[str, Any],
    step_index: int,
    current_agent: str,
    workflow_data: Dict[str, Any]
) -> None:
    """Render individual step card.
    
    Args:
        step: Step information
        step_index: Step index
        current_agent: Currently executing agent
        workflow_data: Workflow data
    """
    
    # Determine step status
    if current_agent == step['key']:
        status = 'running'
        status_color = 'blue'
        status_icon = '🔄'
    elif step_index < get_current_step_index(current_agent):
        status = 'completed'
        status_color = 'green'
        status_icon = '✅'
    else:
        status = 'pending'
        status_color = 'gray'
        status_icon = '⏳'
    
    # Create expandable step card
    with st.expander(f"{status_icon} {step['name']} - {status.title()}", expanded=(status == 'running')):
        col1, col2 = st.columns([3, 1])
        
        with col1:
            st.markdown(f"**描述:** {step['description']}")
            
            # Show step details if running or completed
            if status in ['running', 'completed']:
                render_step_details(step, workflow_data)
        
        with col2:
            # Step metrics
            if status == 'completed':
                st.metric("耗时", "1.2秒")  # This would be real data
                st.metric("Token", "150")   # This would be real data
            elif status == 'running':
                st.metric("进行中", "⏱️")


def render_step_details(step: Dict[str, Any], workflow_data: Dict[str, Any]) -> None:
    """Render detailed step information.
    
    Args:
        step: Step information
        workflow_data: Workflow data
    """
    
    # This would show real step output in a production system
    if step['key'] == 'parsing_agent':
        st.markdown("""
        **解析结果:**
        - 检测到 5 个主要部分
        - 提取了 250 个词
        - 识别了 15 个技能关键词
        """)
    
    elif step['key'] == 'ats_agent':
        st.markdown("""
        **ATS分析结果:**
        - 当前得分: 72.5/100
        - 关键词匹配: 68%
        - 格式兼容性: 85%
        """)
    
    elif step['key'] == 'hr_agent':
        st.markdown("""
        **HR审查结果:**
        - 整体评估: 良好
        - 招聘可能性: 中等
        - 发现 3 个改进点
        """)


def render_workflow_logs(workflow_data: Dict[str, Any]) -> None:
    """Render workflow execution logs.
    
    Args:
        workflow_data: Workflow data dictionary
    """
    
    with st.expander("📋 执行日志"):
        # This would show real logs in a production system
        logs = [
            {"time": "14:30:15", "level": "INFO", "message": "工作流已启动"},
            {"time": "14:30:16", "level": "INFO", "message": "开始文档解析"},
            {"time": "14:30:18", "level": "INFO", "message": "文档解析完成"},
            {"time": "14:30:19", "level": "INFO", "message": "开始ATS分析"},
        ]
        
        for log in logs:
            level_color = {
                "INFO": "blue",
                "WARNING": "orange", 
                "ERROR": "red"
            }.get(log["level"], "gray")
            
            st.markdown(f"""
            <div style="font-family: monospace; margin: 0.25rem 0;">
                <span style="color: gray;">{log["time"]}</span>
                <span style="color: {level_color}; font-weight: bold;">[{log["level"]}]</span>
                {log["message"]}
            </div>
            """, unsafe_allow_html=True)


def get_workflow_steps() -> List[Dict[str, Any]]:
    """Get workflow step definitions.
    
    Returns:
        List of workflow steps
    """
    
    return [
        {
            "key": "parsing_agent",
            "name": "文档解析",
            "description": "使用OCR和NLP技术解析简历内容，提取结构化信息",
            "icon": "📄"
        },
        {
            "key": "ats_agent", 
            "name": "ATS分析",
            "description": "分析简历的ATS兼容性，计算关键词匹配度和格式得分",
            "icon": "🎯"
        },
        {
            "key": "hr_agent",
            "name": "HR审查",
            "description": "从HR角度评估简历，分析招聘吸引力和改进点",
            "icon": "👥"
        },
        {
            "key": "rewrite_agent",
            "name": "优化建议",
            "description": "生成具体的改进建议和重写方案",
            "icon": "✏️"
        },
        {
            "key": "factcheck_agent",
            "name": "一致性检查",
            "description": "验证简历内容的一致性和准确性",
            "icon": "✅"
        }
    ]


def get_status_info(status: str) -> Dict[str, str]:
    """Get status display information.
    
    Args:
        status: Workflow status
        
    Returns:
        Status information dictionary
    """
    
    status_map = {
        'pending': {'icon': '⏳', 'label': '等待中'},
        'running': {'icon': '🔄', 'label': '执行中'},
        'completed': {'icon': '✅', 'label': '已完成'},
        'failed': {'icon': '❌', 'label': '失败'},
        'cancelled': {'icon': '⚪', 'label': '已取消'},
        'paused': {'icon': '⏸️', 'label': '已暂停'}
    }
    
    return status_map.get(status, {'icon': '❓', 'label': '未知'})


def get_agent_info(agent: str) -> Dict[str, str]:
    """Get agent display information.
    
    Args:
        agent: Agent name
        
    Returns:
        Agent information dictionary
    """
    
    agent_map = {
        'parsing_agent': {'icon': '📄', 'label': '文档解析'},
        'ats_agent': {'icon': '🎯', 'label': 'ATS分析'},
        'hr_agent': {'icon': '👥', 'label': 'HR审查'},
        'rewrite_agent': {'icon': '✏️', 'label': '优化建议'},
        'factcheck_agent': {'icon': '✅', 'label': '一致性检查'},
        'none': {'icon': '⚙️', 'label': '准备中'}
    }
    
    return agent_map.get(agent, {'icon': '❓', 'label': '未知'})


def get_current_step_index(current_agent: str) -> int:
    """Get current step index based on agent.
    
    Args:
        current_agent: Current agent name
        
    Returns:
        Step index
    """
    
    agent_order = [
        'parsing_agent',
        'ats_agent', 
        'hr_agent',
        'rewrite_agent',
        'factcheck_agent'
    ]
    
    try:
        return agent_order.index(current_agent)
    except ValueError:
        return 0


def should_auto_refresh(workflow_data: Dict[str, Any]) -> bool:
    """Check if should auto-refresh.
    
    Args:
        workflow_data: Workflow data
        
    Returns:
        True if should auto-refresh
    """
    
    auto_refresh = state_manager.get_value('ui', 'auto_refresh', True)
    active_status = ['pending', 'running']
    
    return auto_refresh and workflow_data.get('status') in active_status


def format_file_size(size_bytes: int) -> str:
    """Format file size for display.
    
    Args:
        size_bytes: Size in bytes
        
    Returns:
        Formatted size string
    """
    
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    else:
        return f"{size_bytes / 1024 / 1024:.1f} MB"


def update_workflow_status(workflow_id: str) -> None:
    """Update workflow status from API.
    
    Args:
        workflow_id: Workflow identifier
    """
    
    try:
        from services.api_client import get_api_client
        
        logger.debug("Updating workflow status from backend", workflow_id=workflow_id)
        
        # Get API client and fetch real status using synchronous method
        api_client = get_api_client()
        workflow_trace = api_client.get_workflow_status_sync(workflow_id)
        
        # Update local state with real data from backend
        workflows = state_manager.get_value('workflow', 'workflows', {})
        if workflow_id in workflows:
            # Update existing workflow data with backend response
            workflows[workflow_id].update({
                "status": workflow_trace.status,
                "progress_percentage": workflow_trace.progress_percentage,
                "current_agent": workflow_trace.current_agent,
                "started_at": workflow_trace.started_at,
                "completed_at": workflow_trace.completed_at,
                "total_duration_ms": workflow_trace.total_duration_ms,
                "agents": [agent.__dict__ for agent in workflow_trace.agents] if workflow_trace.agents else [],
                "metadata": workflow_trace.metadata
            })
            state_manager.set_value('workflow', 'workflows', workflows)
            
            logger.info("Workflow status updated", 
                       workflow_id=workflow_id,
                       status=workflow_trace.status,
                       progress=workflow_trace.progress_percentage)
        
    except Exception as e:
        logger.error("Failed to update workflow status", workflow_id=workflow_id, error=str(e))
        st.error(f"无法更新工作流状态: {str(e)}")


def pause_workflow(workflow_id: str) -> None:
    """Pause workflow execution.
    
    Args:
        workflow_id: Workflow identifier
    """
    
    logger.info("Pausing workflow", workflow_id=workflow_id)
    # Update state
    workflows = state_manager.get_value('workflow', 'workflows', {})
    if workflow_id in workflows:
        workflows[workflow_id]['status'] = 'paused'
        state_manager.set_value('workflow', 'workflows', workflows)


def cancel_workflow(workflow_id: str) -> None:
    """Cancel workflow execution.
    
    Args:
        workflow_id: Workflow identifier
    """
    
    logger.info("Cancelling workflow", workflow_id=workflow_id)
    # Update state
    workflows = state_manager.get_value('workflow', 'workflows', {})
    if workflow_id in workflows:
        workflows[workflow_id]['status'] = 'cancelled'
        state_manager.set_value('workflow', 'workflows', workflows)


if __name__ == "__main__":
    render()