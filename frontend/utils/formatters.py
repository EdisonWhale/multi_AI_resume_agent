"""Formatting utilities for Resume AI Frontend."""

import time
from datetime import datetime, timedelta
from typing import Union, Optional


def format_datetime(
    dt: Union[datetime, str, float],
    format_type: str = "default"
) -> str:
    """Format datetime for display.
    
    Args:
        dt: Datetime object, ISO string, or timestamp
        format_type: Format type ('default', 'short', 'relative', 'time_only')
        
    Returns:
        Formatted datetime string
    """
    
    try:
        # Convert to datetime object
        if isinstance(dt, str):
            # Try ISO format first
            try:
                dt_obj = datetime.fromisoformat(dt.replace('Z', '+00:00'))
            except ValueError:
                # Try common formats
                for fmt in ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%H:%M:%S"]:
                    try:
                        dt_obj = datetime.strptime(dt, fmt)
                        break
                    except ValueError:
                        continue
                else:
                    return dt  # Return original if parsing fails
        elif isinstance(dt, (int, float)):
            dt_obj = datetime.fromtimestamp(dt)
        else:
            dt_obj = dt
        
        # Format based on type
        if format_type == "short":
            return dt_obj.strftime("%m/%d %H:%M")
        elif format_type == "relative":
            return format_relative_time(dt_obj)
        elif format_type == "time_only":
            return dt_obj.strftime("%H:%M:%S")
        else:  # default
            return dt_obj.strftime("%Y-%m-%d %H:%M:%S")
            
    except Exception:
        return str(dt)


def format_relative_time(dt: datetime) -> str:
    """Format datetime as relative time.
    
    Args:
        dt: Datetime object
        
    Returns:
        Relative time string (e.g., "2分钟前", "1小时前")
    """
    
    now = datetime.now()
    diff = now - dt
    
    if diff.total_seconds() < 60:
        return f"{int(diff.total_seconds())}秒前"
    elif diff.total_seconds() < 3600:
        return f"{int(diff.total_seconds() / 60)}分钟前"
    elif diff.total_seconds() < 86400:
        return f"{int(diff.total_seconds() / 3600)}小时前"
    elif diff.days < 7:
        return f"{diff.days}天前"
    else:
        return dt.strftime("%Y-%m-%d")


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
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / 1024 / 1024:.1f} MB"
    else:
        return f"{size_bytes / 1024 / 1024 / 1024:.1f} GB"


def format_duration(seconds: Union[int, float]) -> str:
    """Format duration for display.
    
    Args:
        seconds: Duration in seconds
        
    Returns:
        Formatted duration string
    """
    
    if seconds < 60:
        return f"{seconds:.1f}秒"
    elif seconds < 3600:
        minutes = int(seconds // 60)
        remaining_seconds = int(seconds % 60)
        return f"{minutes}分{remaining_seconds}秒"
    else:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        return f"{hours}小时{minutes}分钟"


def format_percentage(value: float, decimal_places: int = 1) -> str:
    """Format percentage for display.
    
    Args:
        value: Percentage value (0-100)
        decimal_places: Number of decimal places
        
    Returns:
        Formatted percentage string
    """
    
    return f"{value:.{decimal_places}f}%"


def format_score(score: float, max_score: float = 100.0) -> str:
    """Format score for display.
    
    Args:
        score: Score value
        max_score: Maximum possible score
        
    Returns:
        Formatted score string
    """
    
    percentage = (score / max_score) * 100
    return f"{score:.1f}/{max_score:.0f} ({percentage:.1f}%)"


def format_currency(amount: float, currency: str = "CNY") -> str:
    """Format currency for display.
    
    Args:
        amount: Amount value
        currency: Currency code
        
    Returns:
        Formatted currency string
    """
    
    if currency == "CNY":
        return f"¥{amount:,.2f}"
    elif currency == "USD":
        return f"${amount:,.2f}"
    elif currency == "EUR":
        return f"€{amount:,.2f}"
    else:
        return f"{amount:,.2f} {currency}"


def format_count(count: int, singular: str, plural: Optional[str] = None) -> str:
    """Format count with proper singular/plural form.
    
    Args:
        count: Count value
        singular: Singular form
        plural: Plural form (defaults to singular + 's')
        
    Returns:
        Formatted count string
    """
    
    if plural is None:
        plural = singular + "s"
    
    if count == 1:
        return f"{count} {singular}"
    else:
        return f"{count} {plural}"


def format_list(items: list, max_items: int = 3, separator: str = ", ") -> str:
    """Format list for display with truncation.
    
    Args:
        items: List of items
        max_items: Maximum items to show before truncation
        separator: Separator between items
        
    Returns:
        Formatted list string
    """
    
    if not items:
        return "无"
    
    if len(items) <= max_items:
        return separator.join(str(item) for item in items)
    else:
        visible_items = items[:max_items]
        remaining = len(items) - max_items
        formatted = separator.join(str(item) for item in visible_items)
        return f"{formatted} 和其他{remaining}项"


def format_workflow_status(status: str) -> dict:
    """Format workflow status for display.
    
    Args:
        status: Workflow status
        
    Returns:
        Dictionary with formatted status info
    """
    
    status_map = {
        'pending': {
            'label': '等待中',
            'icon': '⏳',
            'color': 'orange',
            'description': '工作流已创建，等待执行'
        },
        'running': {
            'label': '执行中',
            'icon': '🔄',
            'color': 'blue',
            'description': '工作流正在执行中'
        },
        'completed': {
            'label': '已完成',
            'icon': '✅',
            'color': 'green',
            'description': '工作流已成功完成'
        },
        'failed': {
            'label': '失败',
            'icon': '❌',
            'color': 'red',
            'description': '工作流执行失败'
        },
        'cancelled': {
            'label': '已取消',
            'icon': '⚪',
            'color': 'gray',
            'description': '工作流已被取消'
        },
        'paused': {
            'label': '已暂停',
            'icon': '⏸️',
            'color': 'yellow',
            'description': '工作流已暂停执行'
        }
    }
    
    return status_map.get(status, {
        'label': '未知',
        'icon': '❓',
        'color': 'gray',
        'description': '未知状态'
    })


def format_agent_name(agent_key: str) -> dict:
    """Format agent name for display.
    
    Args:
        agent_key: Agent key/identifier
        
    Returns:
        Dictionary with formatted agent info
    """
    
    agent_map = {
        'parsing_agent': {
            'name': '文档解析',
            'icon': '📄',
            'description': '解析简历文档内容'
        },
        'ats_agent': {
            'name': 'ATS分析',
            'icon': '🎯',
            'description': '分析ATS兼容性'
        },
        'hr_agent': {
            'name': 'HR审查',
            'icon': '👥',
            'description': 'HR视角评估'
        },
        'rewrite_agent': {
            'name': '优化建议',
            'icon': '✏️',
            'description': '生成优化建议'
        },
        'factcheck_agent': {
            'name': '一致性检查',
            'icon': '✅',
            'description': '验证内容一致性'
        }
    }
    
    return agent_map.get(agent_key, {
        'name': '未知Agent',
        'icon': '❓',
        'description': '未知处理步骤'
    })


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate text with suffix.
    
    Args:
        text: Text to truncate
        max_length: Maximum length
        suffix: Suffix to add when truncated
        
    Returns:
        Truncated text
    """
    
    if len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix


def format_json_preview(data: dict, max_lines: int = 5) -> str:
    """Format JSON data for preview display.
    
    Args:
        data: JSON data
        max_lines: Maximum lines to show
        
    Returns:
        Formatted JSON preview
    """
    
    try:
        import json
        formatted = json.dumps(data, indent=2, ensure_ascii=False)
        lines = formatted.split('\n')
        
        if len(lines) <= max_lines:
            return formatted
        else:
            preview_lines = lines[:max_lines]
            remaining = len(lines) - max_lines
            preview_lines.append(f"... (还有{remaining}行)")
            return '\n'.join(preview_lines)
            
    except Exception:
        return str(data)