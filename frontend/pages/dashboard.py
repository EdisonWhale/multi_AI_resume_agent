"""Dashboard page showing system overview and user activity."""

from typing import Dict, Any, List
import streamlit as st
from datetime import datetime, timedelta

from core.logging import get_logger
from core.state import state_manager
from config.settings import get_settings
from utils.formatters import format_datetime, format_file_size, format_percentage
from utils.session import SessionManager

logger = get_logger(__name__)
settings = get_settings()
session_manager = SessionManager()


def render() -> None:
    """Render the dashboard page."""
    
    st.markdown("# 📊 控制面板")
    
    # Initialize session if needed
    session_manager.initialize_session()
    
    # Render dashboard sections
    render_system_status()
    render_recent_activity()
    render_usage_statistics()
    render_quick_actions()


def render_system_status() -> None:
    """Render system status section."""
    
    st.markdown("## 🔧 系统状态")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        # API status (mock data)
        api_status = "正常"
        api_color = "green"
        st.metric(
            "API状态",
            f":{api_color}[{api_status}]",
            help="后端API服务状态"
        )
    
    with col2:
        # Response time (mock data)
        response_time = "156ms"
        st.metric(
            "响应时间",
            response_time,
            delta="-12ms",
            help="平均API响应时间"
        )
    
    with col3:
        # Session info
        session_duration = session_manager.get_session_duration()
        duration_str = f"{session_duration/60:.1f}分钟"
        st.metric(
            "会话时长",
            duration_str,
            help="当前会话持续时间"
        )
    
    with col4:
        # Memory usage (mock data)
        memory_usage = 45
        st.metric(
            "内存使用",
            format_percentage(memory_usage),
            delta="3%",
            help="系统内存使用率"
        )


def render_recent_activity() -> None:
    """Render recent activity section."""
    
    st.markdown("## 📈 最近活动")
    
    # Get workflows from state
    workflows = state_manager.get_value('workflow', 'workflows', {})
    
    if not workflows:
        st.info("📭 暂无活动记录")
        return
    
    # Convert workflows to activity list
    activities = []
    for workflow_id, workflow_data in workflows.items():
        activities.append({
            'id': workflow_id,
            'filename': workflow_data.get('filename', 'Unknown'),
            'status': workflow_data.get('status', 'unknown'),
            'created_at': workflow_data.get('created_at', 'Unknown'),
            'progress': workflow_data.get('progress_percentage', 0.0)
        })
    
    # Sort by creation time (mock sort for now)
    activities.reverse()
    
    # Display activities
    for activity in activities[:5]:  # Show only last 5
        with st.container():
            col1, col2, col3, col4 = st.columns([3, 2, 2, 1])
            
            with col1:
                st.markdown(f"**📄 {activity['filename']}**")
            
            with col2:
                status_info = get_status_display(activity['status'])
                st.markdown(f"{status_info['icon']} {status_info['label']}")
            
            with col3:
                if activity['status'] == 'running':
                    st.progress(activity['progress'] / 100.0)
                    st.caption(f"{activity['progress']:.1f}%")
                else:
                    st.caption(f"创建于 {activity['created_at']}")
            
            with col4:
                if st.button("查看", key=f"view_{activity['id']}"):
                    state_manager.set_value('workflow', 'current_workflow_id', activity['id'])
                    if activity['status'] == 'completed':
                        state_manager.set_value('app', 'current_page', 'results')
                    else:
                        state_manager.set_value('app', 'current_page', 'workflow')
                    st.rerun()
            
            st.divider()


def render_usage_statistics() -> None:
    """Render usage statistics section."""
    
    st.markdown("## 📊 使用统计")
    
    # Mock statistics data
    stats = {
        'total_files_processed': 15,
        'total_workflows': 12,
        'success_rate': 92.3,
        'avg_processing_time': 145,
        'total_storage_used': 1024 * 1024 * 25,  # 25MB
        'api_calls_today': 47
    }
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric(
            "处理文件总数",
            stats['total_files_processed'],
            delta="2",
            help="总共处理的简历文件数量"
        )
        
        st.metric(
            "成功率",
            format_percentage(stats['success_rate']),
            delta="1.2%",
            help="工作流成功完成率"
        )
    
    with col2:
        st.metric(
            "工作流总数",
            stats['total_workflows'],
            delta="1",
            help="创建的工作流总数"
        )
        
        st.metric(
            "平均处理时间",
            f"{stats['avg_processing_time']}秒",
            delta="-15秒",
            help="平均工作流执行时间"
        )
    
    with col3:
        st.metric(
            "存储使用",
            format_file_size(stats['total_storage_used']),
            delta="2.1MB",
            help="总存储空间使用量"
        )
        
        st.metric(
            "今日API调用",
            stats['api_calls_today'],
            delta="12",
            help="今天的API调用次数"
        )


def render_quick_actions() -> None:
    """Render quick actions section."""
    
    st.markdown("## ⚡ 快速操作")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if st.button("📤 上传新文件", type="primary"):
            state_manager.set_value('app', 'current_page', 'upload')
            st.rerun()
    
    with col2:
        if st.button("📊 查看最新结果"):
            # Find most recent completed workflow
            workflows = state_manager.get_value('workflow', 'workflows', {})
            completed_workflows = [
                (wf_id, wf_data) for wf_id, wf_data in workflows.items()
                if wf_data.get('status') == 'completed'
            ]
            
            if completed_workflows:
                # Sort by creation time and get the latest
                latest_workflow_id = completed_workflows[-1][0]
                state_manager.set_value('workflow', 'current_workflow_id', latest_workflow_id)
                state_manager.set_value('app', 'current_page', 'results')
                st.rerun()
            else:
                st.warning("⚠️ 暂无已完成的分析结果")
    
    with col3:
        if st.button("🔄 刷新数据"):
            # Refresh all data
            st.cache_data.clear()
            st.success("✅ 数据已刷新")
            st.rerun()
    
    with col4:
        if st.button("🗑️ 清理缓存"):
            # Clear session data
            state_manager.clear_state()
            session_manager.clear_session()
            st.success("✅ 缓存已清理")
            st.rerun()


def get_status_display(status: str) -> Dict[str, str]:
    """Get status display information.
    
    Args:
        status: Workflow status
        
    Returns:
        Status display information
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


def render_system_info() -> None:
    """Render system information section."""
    
    with st.expander("🔧 系统信息"):
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**前端信息**")
            st.text(f"环境: {settings.environment}")
            st.text(f"调试模式: {settings.debug}")
            st.text(f"版本: 1.0.0")
            
            session_info = session_manager.get_session_info()
            st.text(f"会话ID: {session_info['session_id'][:8]}...")
        
        with col2:
            st.markdown("**后端信息**")
            st.text(f"API地址: {settings.api.base_url}")
            st.text(f"超时时间: {settings.api.timeout_seconds}秒")
            st.text(f"重试次数: {settings.api.max_retries}")
            
            st.text(f"最大文件大小: {settings.upload.max_file_size_mb}MB")


def render_performance_metrics() -> None:
    """Render performance metrics section."""
    
    with st.expander("📈 性能指标"):
        # Mock performance data
        metrics = [
            {'name': 'API响应时间', 'value': '156ms', 'trend': 'down'},
            {'name': '页面加载时间', 'value': '0.8s', 'trend': 'stable'},
            {'name': '内存使用', 'value': '45MB', 'trend': 'up'},
            {'name': 'CPU使用率', 'value': '23%', 'trend': 'down'}
        ]
        
        for metric in metrics:
            col1, col2, col3 = st.columns([2, 1, 1])
            
            with col1:
                st.text(metric['name'])
            
            with col2:
                st.text(metric['value'])
            
            with col3:
                if metric['trend'] == 'up':
                    st.text("📈")
                elif metric['trend'] == 'down':
                    st.text("📉")
                else:
                    st.text("➡️")


def render_recent_errors() -> None:
    """Render recent errors section."""
    
    with st.expander("⚠️ 最近错误"):
        # Mock error data
        errors = [
            {
                'time': '14:32:15',
                'level': 'WARNING',
                'message': 'API响应时间较长 (2.3s)'
            },
            {
                'time': '14:28:42',
                'level': 'ERROR',
                'message': '文件上传失败: 文件格式不支持'
            },
            {
                'time': '14:15:33',
                'level': 'INFO',
                'message': '会话已自动续期'
            }
        ]
        
        if not errors:
            st.success("✅ 暂无错误记录")
        else:
            for error in errors:
                level_color = {
                    'INFO': 'blue',
                    'WARNING': 'orange',
                    'ERROR': 'red'
                }.get(error['level'], 'gray')
                
                st.markdown(f"""
                <div style="font-family: monospace; margin: 0.25rem 0;">
                    <span style="color: gray;">{error['time']}</span>
                    <span style="color: {level_color}; font-weight: bold;">[{error['level']}]</span>
                    {error['message']}
                </div>
                """, unsafe_allow_html=True)


# Add additional dashboard widgets
def render_dashboard_widgets() -> None:
    """Render additional dashboard widgets."""
    
    # Create two columns for widgets
    col1, col2 = st.columns(2)
    
    with col1:
        render_system_info()
        render_performance_metrics()
    
    with col2:
        render_recent_errors()


if __name__ == "__main__":
    render()
    render_dashboard_widgets()