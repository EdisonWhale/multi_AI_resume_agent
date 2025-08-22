"""
Thread Manager for v1.2 - Direct PostgreSQL thread management without ConversationService
"""

import json
import uuid
from datetime import datetime
from typing import Optional, Dict, Any, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete
from sqlalchemy.sql import text

from ..core.logging import get_logger
from ..core.exceptions import DatabaseError

logger = get_logger(__name__)


class ThreadManager:
    """
    简化的线程管理器，专为v1.2 Thread架构设计
    
    直接操作thread_records表，无需依赖ConversationService
    """
    
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session
    
    async def create_thread_record(
        self, 
        thread_id: str, 
        user_id: str, 
        initial_state: Dict[str, Any]
    ) -> bool:
        """创建线程记录"""
        try:
            # 直接插入thread_records表
            insert_sql = text("""
                INSERT INTO thread_records (
                    thread_id, user_id, status, current_stage, 
                    progress_percentage, is_active, waiting_for_user,
                    expected_user_input, interrupted, 
                    job_description, user_preferences, workflow_config,
                    message_count, error_count, last_activity_at
                ) VALUES (
                    :thread_id, :user_id, :status, :current_stage,
                    :progress_percentage, :is_active, :waiting_for_user,
                    :expected_user_input, :interrupted,
                    :job_description, :user_preferences, :workflow_config,
                    :message_count, :error_count, :last_activity_at
                )
            """)
            
            await self.db_session.execute(insert_sql, {
                "thread_id": thread_id,
                "user_id": user_id,
                "status": "INITIALIZED",
                "current_stage": initial_state.get("current_stage", "initialized"),
                "progress_percentage": initial_state.get("progress_percentage", 0.0),
                "is_active": True,
                "waiting_for_user": initial_state.get("waiting_for_user", True),
                "expected_user_input": initial_state.get("expected_user_input"),
                "interrupted": initial_state.get("interrupted", False),
                "job_description": initial_state.get("job_description"),
                "user_preferences": json.dumps(initial_state.get("user_preferences", {})),
                "workflow_config": json.dumps(initial_state.get("workflow_config", {})),
                "message_count": 0,
                "error_count": 0,
                "last_activity_at": datetime.utcnow()
            })
            
            await self.db_session.commit()
            logger.info(f"Created thread record: {thread_id}")
            return True
            
        except Exception as e:
            await self.db_session.rollback()
            logger.error(f"Failed to create thread record {thread_id}: {str(e)}")
            raise DatabaseError(f"Failed to create thread record: {str(e)}")
    
    async def get_thread_record(self, thread_id: str) -> Optional[Dict[str, Any]]:
        """获取线程记录"""
        try:
            select_sql = text("SELECT * FROM thread_records WHERE thread_id = :thread_id")
            result = await self.db_session.execute(select_sql, {"thread_id": thread_id})
            row = result.fetchone()
            
            if row:
                return dict(row._mapping)
            return None
            
        except Exception as e:
            logger.error(f"Failed to get thread record {thread_id}: {str(e)}")
            raise DatabaseError(f"Failed to get thread record: {str(e)}")
    
    async def update_thread_activity(self, thread_id: str, state: Dict[str, Any]) -> bool:
        """更新线程活动状态"""
        try:
            update_sql = text("""
                UPDATE thread_records 
                SET 
                    current_stage = :current_stage,
                    progress_percentage = :progress_percentage,
                    waiting_for_user = :waiting_for_user,
                    expected_user_input = :expected_user_input,
                    interrupted = :interrupted,
                    last_activity_at = :last_activity_at,
                    message_count = message_count + 1
                WHERE thread_id = :thread_id
            """)
            
            await self.db_session.execute(update_sql, {
                "thread_id": thread_id,
                "current_stage": state.get("current_stage", "processing"),
                "progress_percentage": state.get("progress_percentage", 0.0),
                "waiting_for_user": state.get("waiting_for_user", False),
                "expected_user_input": state.get("expected_user_input"),
                "interrupted": state.get("interrupted", False),
                "last_activity_at": datetime.utcnow()
            })
            
            await self.db_session.commit()
            return True
            
        except Exception as e:
            await self.db_session.rollback()
            logger.error(f"Failed to update thread activity {thread_id}: {str(e)}")
            return False
    
    async def get_recent_messages(self, thread_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """获取最近的消息（从thread_messages表）"""
        try:
            select_sql = text("""
                SELECT * FROM thread_messages 
                WHERE thread_id = :thread_id 
                ORDER BY sequence_number DESC 
                LIMIT :limit
            """)
            
            result = await self.db_session.execute(select_sql, {
                "thread_id": thread_id, 
                "limit": limit
            })
            
            messages = []
            for row in result.fetchall():
                messages.append(dict(row._mapping))
            
            return messages
            
        except Exception as e:
            logger.error(f"Failed to get recent messages for {thread_id}: {str(e)}")
            return []
    
    async def delete_thread(self, thread_id: str) -> bool:
        """删除线程及相关数据"""
        try:
            # 删除相关消息
            delete_messages_sql = text("DELETE FROM thread_messages WHERE thread_id = :thread_id")
            await self.db_session.execute(delete_messages_sql, {"thread_id": thread_id})
            
            # 删除线程记录
            delete_thread_sql = text("DELETE FROM thread_records WHERE thread_id = :thread_id")
            result = await self.db_session.execute(delete_thread_sql, {"thread_id": thread_id})
            
            await self.db_session.commit()
            
            if result.rowcount > 0:
                logger.info(f"Deleted thread: {thread_id}")
                return True
            return False
            
        except Exception as e:
            await self.db_session.rollback()
            logger.error(f"Failed to delete thread {thread_id}: {str(e)}")
            return False


async def get_thread_manager(db_session: AsyncSession) -> ThreadManager:
    """获取线程管理器依赖"""
    return ThreadManager(db_session)