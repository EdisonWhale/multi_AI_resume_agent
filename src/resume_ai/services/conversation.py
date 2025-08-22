"""Conversation service for managing dialogue sessions and database operations."""

import uuid
import asyncio
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, func, and_, or_
from sqlalchemy.orm import selectinload

from langgraph.checkpoint.postgres import PostgresSaver
# from langgraph.store import Store  # TODO: Add when Store is available

from ..core.logging import get_logger
from ..core.exceptions import ConversationError, ValidationError
from ..models.conversation import (
    ConversationThread,
    ConversationMessage,
    ConversationFile,
    ConversationStatus
)
from ..schemas.conversation import (
    ConversationState,
    ConversationContext,
    ConversationStartRequest,
    ConversationStatusResponse,
    ConversationMessageResponse,
    ConversationMessage as ConversationMessageSchema,
    ConversationRole,
    MessageType,
    create_initial_conversation_state
)
from .intent_recognition import IntentRecognitionService

logger = get_logger(__name__)


class ConversationService:
    """
    Service for managing conversation lifecycle and database operations.
    
    Handles conversation threads, messages, file attachments, and coordinates
    with LangGraph checkpointer and store for persistent state management.
    """
    
    def __init__(
        self,
        checkpointer: PostgresSaver,
        # store: Store,  # TODO: Add when Store is available  
        db_session: AsyncSession
    ):
        """Initialize conversation service."""
        
        self.checkpointer = checkpointer
        # self.store = store  # TODO: Add when Store is available
        self.db_session = db_session
        
        # Initialize supporting services
        self.intent_service = IntentRecognitionService()
        
        logger.info("Conversation service initialized")
    
    # ==================== CONVERSATION THREAD MANAGEMENT ====================
    
    async def create_conversation_thread(
        self,
        request: ConversationStartRequest
    ) -> Tuple[str, ConversationThread]:
        """
        Create a new conversation thread.
        
        Args:
            request: Conversation start request
            
        Returns:
            Tuple of (thread_id, conversation_thread_model)
        """
        
        try:
            thread_id = str(uuid.uuid4())
            langgraph_thread_id = f"conv_{thread_id}"
            
            # Create database record
            conversation_thread = ConversationThread(
                user_id=request.user_id,
                langgraph_thread_id=langgraph_thread_id,
                title=f"简历优化对话 - {datetime.utcnow().strftime('%Y-%m-%d %H:%M')}",
                description=f"为用户 {request.user_id} 创建的简历优化对话",
                status=ConversationStatus.ACTIVE,
                current_stage="initialization",
                user_preferences=request.user_preferences or {},
                conversation_config={
                    "workflow_type": request.workflow_type,
                    "auto_apply_patches": request.auto_apply_patches
                },
                auto_apply_patches=request.auto_apply_patches,
                job_description=request.job_description
            )
            
            conversation_thread.mark_started()
            
            self.db_session.add(conversation_thread)
            await self.db_session.commit()
            
            logger.info(f"Created conversation thread {langgraph_thread_id} for user {request.user_id}")
            
            # Return the langgraph_thread_id which is what's actually stored in DB
            return langgraph_thread_id, conversation_thread
            
        except Exception as e:
            await self.db_session.rollback()
            logger.error(f"Failed to create conversation thread: {str(e)}")
            raise ConversationError(f"Failed to create conversation: {str(e)}") from e
    
    async def create_thread_record(
        self,
        thread_id: str,
        user_id: str,
        initial_state: Dict[str, Any]
    ) -> Optional[ConversationThread]:
        """
        Create a new thread record in the database.
        
        Args:
            thread_id: Thread ID
            user_id: User ID
            initial_state: Initial thread state
            
        Returns:
            ConversationThread record if successful, None otherwise
        """
        try:
            # Extract UUID from thread_id if it has prefix, otherwise generate new one
            if thread_id.startswith("thread_"):
                actual_uuid = thread_id[7:]  # Remove "thread_" prefix
            else:
                actual_uuid = thread_id
                
            thread_record = ConversationThread(
                id=uuid.UUID(actual_uuid),
                user_id=user_id,
                langgraph_thread_id=thread_id,  # Store the full thread_id as is
                status=ConversationStatus.ACTIVE
                # Note: initial_state can be stored in conversation_config if needed
            )
            
            self.db_session.add(thread_record)
            await self.db_session.commit()
            await self.db_session.refresh(thread_record)
            
            logger.info(f"Created thread record: {thread_id}")
            return thread_record
            
        except Exception as e:
            await self.db_session.rollback()
            logger.error(f"Failed to create thread record: {e}")
            return None
    
    async def get_conversation_thread(self, thread_id: str) -> Optional[ConversationThread]:
        """Get conversation thread by ID."""
        
        try:
            # The thread_id should match langgraph_thread_id directly (already includes any prefixes)
            stmt = select(ConversationThread).where(
                ConversationThread.langgraph_thread_id == thread_id
            ).options(
                selectinload(ConversationThread.messages),
                selectinload(ConversationThread.file_attachments)
            )
            
            result = await self.db_session.execute(stmt)
            return result.scalar_one_or_none()
            
        except Exception as e:
            logger.error(f"Failed to get conversation thread: {str(e)}")
            return None
    
    async def list_user_conversations(
        self,
        user_id: str,
        limit: int = 50,
        offset: int = 0,
        status_filter: Optional[ConversationStatus] = None
    ) -> List[ConversationThread]:
        """List conversations for a user."""
        
        try:
            stmt = select(ConversationThread).where(
                ConversationThread.user_id == user_id
            )
            
            if status_filter:
                stmt = stmt.where(ConversationThread.status == status_filter)
            
            stmt = stmt.order_by(
                ConversationThread.last_activity_at.desc()
            ).limit(limit).offset(offset)
            
            result = await self.db_session.execute(stmt)
            return result.scalars().all()
            
        except Exception as e:
            logger.error(f"Failed to list conversations: {str(e)}")
            return []
    
    async def update_conversation_status(
        self,
        thread_id: str,
        status: ConversationStatus,
        error_message: Optional[str] = None
    ) -> bool:
        """Update conversation status."""
        
        try:
            stmt = update(ConversationThread).where(
                ConversationThread.langgraph_thread_id == thread_id
            ).values(
                status=status,
                last_activity_at=datetime.utcnow(),
                last_error_message=error_message,
                completed_at=datetime.utcnow() if status in [
                    ConversationStatus.COMPLETED,
                    ConversationStatus.FAILED,
                    ConversationStatus.CANCELLED
                ] else None
            )
            
            result = await self.db_session.execute(stmt)
            await self.db_session.commit()
            
            return result.rowcount > 0
            
        except Exception as e:
            await self.db_session.rollback()
            logger.error(f"Failed to update conversation status: {str(e)}")
            return False
    
    async def update_conversation_progress(
        self,
        thread_id: str,
        progress_percentage: float,
        current_stage: str,
        completed_stages: List[str]
    ) -> bool:
        """Update conversation progress."""
        
        try:
            stmt = update(ConversationThread).where(
                ConversationThread.langgraph_thread_id == thread_id
            ).values(
                progress_percentage=progress_percentage,
                current_stage=current_stage,
                completed_stages=completed_stages,
                last_activity_at=datetime.utcnow()
            )
            
            result = await self.db_session.execute(stmt)
            await self.db_session.commit()
            
            return result.rowcount > 0
            
        except Exception as e:
            await self.db_session.rollback()
            logger.error(f"Failed to update conversation progress: {str(e)}")
            return False
    
    # ==================== MESSAGE MANAGEMENT ====================
    
    async def add_message(
        self,
        thread_id: str,
        message: ConversationMessageSchema
    ) -> Optional[ConversationMessage]:
        """Add a message to conversation thread."""
        
        try:
            # Get conversation thread
            thread = await self.get_conversation_thread(thread_id)
            if not thread:
                raise ConversationError(f"Conversation thread {thread_id} not found")
            
            # Get next sequence number
            stmt = select(func.coalesce(func.max(ConversationMessage.sequence_number), 0)).where(
                ConversationMessage.thread_id == thread.id
            )
            result = await self.db_session.execute(stmt)
            next_sequence = result.scalar() + 1
            
            # Create message record
            db_message = ConversationMessage(
                thread_id=thread.id,
                sequence_number=next_sequence,
                role=message.role.value,
                content=message.content,
                message_type=message.message_type.value,
                agent_type=message.agent_type.value if message.agent_type else None,
                agent_name=message.agent_name,
                metadata=message.metadata,
                requires_user_input=message.requires_user_input,
                expected_input_type=message.expected_input_type,
                progress_percentage=message.progress_percentage,
                has_error=message.message_type == MessageType.ERROR
            )
            
            self.db_session.add(db_message)
            
            # Update thread counters
            thread.increment_message_count(message.role.value)
            
            await self.db_session.commit()
            
            logger.debug(f"Added message {db_message.id} to thread {thread_id}")
            
            return db_message
            
        except Exception as e:
            await self.db_session.rollback()
            logger.error(f"Failed to add message: {str(e)}")
            return None
    
    async def get_conversation_messages(
        self,
        thread_id: str,
        limit: int = 100,
        offset: int = 0,
        include_system: bool = True
    ) -> List[ConversationMessage]:
        """Get messages from conversation thread."""
        
        try:
            thread = await self.get_conversation_thread(thread_id)
            if not thread:
                return []
            
            stmt = select(ConversationMessage).where(
                ConversationMessage.thread_id == thread.id
            )
            
            if not include_system:
                stmt = stmt.where(ConversationMessage.role != "system")
            
            stmt = stmt.order_by(
                ConversationMessage.sequence_number.asc()
            ).limit(limit).offset(offset)
            
            result = await self.db_session.execute(stmt)
            return result.scalars().all()
            
        except Exception as e:
            logger.error(f"Failed to get messages: {str(e)}")
            return []
    
    async def get_recent_messages(
        self,
        thread_id: str,
        count: int = 10
    ) -> List[ConversationMessage]:
        """Get recent messages from conversation."""
        
        try:
            thread = await self.get_conversation_thread(thread_id)
            if not thread:
                return []
            
            stmt = select(ConversationMessage).where(
                ConversationMessage.thread_id == thread.id
            ).order_by(
                ConversationMessage.sequence_number.desc()
            ).limit(count)
            
            result = await self.db_session.execute(stmt)
            messages = result.scalars().all()
            
            # Reverse to get chronological order
            return list(reversed(messages))
            
        except Exception as e:
            logger.error(f"Failed to get recent messages: {str(e)}")
            return []
    
    # ==================== FILE MANAGEMENT ====================
    
    async def add_file_attachment(
        self,
        thread_id: str,
        filename: str,
        file_content: bytes,
        mime_type: str,
        original_filename: str
    ) -> Optional[ConversationFile]:
        """Add file attachment to conversation."""
        
        try:
            thread = await self.get_conversation_thread(thread_id)
            if not thread:
                raise ConversationError(f"Conversation thread {thread_id} not found")
            
            # Create file record
            file_attachment = ConversationFile(
                thread_id=thread.id,
                filename=filename,
                original_filename=original_filename,
                file_size_bytes=len(file_content),
                mime_type=mime_type,
                file_content=file_content,
                processing_status="uploaded",
                file_metadata={}
            )
            
            self.db_session.add(file_attachment)
            
            # Update thread filename
            thread.uploaded_filename = original_filename
            thread.update_activity()
            
            await self.db_session.commit()
            
            logger.info(f"Added file {filename} to conversation {thread_id}")
            
            return file_attachment
            
        except Exception as e:
            await self.db_session.rollback()
            logger.error(f"Failed to add file attachment: {str(e)}")
            return None
    
    async def get_file_attachment(
        self,
        thread_id: str,
        filename: str
    ) -> Optional[ConversationFile]:
        """Get file attachment from conversation."""
        
        try:
            thread = await self.get_conversation_thread(thread_id)
            if not thread:
                return None
            
            stmt = select(ConversationFile).where(
                and_(
                    ConversationFile.thread_id == thread.id,
                    ConversationFile.filename == filename
                )
            )
            
            result = await self.db_session.execute(stmt)
            return result.scalar_one_or_none()
            
        except Exception as e:
            logger.error(f"Failed to get file attachment: {str(e)}")
            return None
    
    # ==================== CONVERSATION STATE MANAGEMENT ====================
    
    async def sync_langgraph_state(
        self,
        thread_id: str,
        conversation_state: ConversationState
    ) -> bool:
        """Sync conversation state with database."""
        
        try:
            thread = await self.get_conversation_thread(thread_id)
            if not thread:
                return False
            
            # Update thread with state information
            thread.current_stage = conversation_state.get("conversation_stage", "").value if hasattr(conversation_state.get("conversation_stage", ""), 'value') else str(conversation_state.get("conversation_stage", ""))
            thread.progress_percentage = conversation_state.get("progress_percentage", 0.0)
            thread.completed_stages = conversation_state.get("completed_stages", [])
            thread.waiting_for_user = conversation_state.get("waiting_for_user", False)
            thread.expected_user_input = conversation_state.get("expected_user_input")
            thread.last_user_intent = conversation_state.get("user_intent", {}).value if hasattr(conversation_state.get("user_intent", {}), 'value') else str(conversation_state.get("user_intent", ""))
            
            # Update token usage and cost
            thread.total_tokens_used = conversation_state.get("total_tokens_used", 0)
            thread.estimated_cost_usd = conversation_state.get("estimated_cost_usd", 0.0)
            
            # Update error tracking
            error_messages = conversation_state.get("error_messages", [])
            if error_messages:
                thread.error_count = len(error_messages)
                thread.last_error_message = error_messages[-1] if error_messages else None
            
            thread.update_activity()
            
            await self.db_session.commit()
            
            return True
            
        except Exception as e:
            await self.db_session.rollback()
            logger.error(f"Failed to sync LangGraph state: {str(e)}")
            return False
    
    async def create_conversation_context(
        self,
        thread_id: str
    ) -> Optional[ConversationContext]:
        """Create conversation context from thread data."""
        
        try:
            thread = await self.get_conversation_thread(thread_id)
            if not thread:
                return None
            
            # Get recent messages for statistics
            messages = await self.get_conversation_messages(thread_id, limit=100)
            
            # Calculate statistics
            user_messages = sum(1 for msg in messages if msg.role == "user")
            assistant_messages = sum(1 for msg in messages if msg.role == "assistant")
            agent_messages = sum(1 for msg in messages if msg.role == "agent")
            
            context = ConversationContext(
                session_id=thread_id,
                user_id=thread.user_id,
                created_at=thread.created_at,
                last_active=thread.last_activity_at,
                current_stage=thread.current_stage,
                is_active=thread.status == ConversationStatus.ACTIVE,
                is_waiting_for_user=thread.waiting_for_user,
                progress_percentage=thread.progress_percentage,
                stages_completed=thread.completed_stages,
                total_messages=thread.message_count,
                user_messages=user_messages,
                assistant_messages=assistant_messages,
                agent_messages=agent_messages,
                user_preferences=thread.user_preferences
            )
            
            return context
            
        except Exception as e:
            logger.error(f"Failed to create conversation context: {str(e)}")
            return None
    
    # ==================== CONVERSATION CLEANUP ====================
    
    async def cleanup_expired_conversations(
        self,
        timeout_hours: int = 24
    ) -> int:
        """Clean up expired conversations."""
        
        try:
            cutoff_time = datetime.utcnow() - timedelta(hours=timeout_hours)
            
            # Find expired active conversations
            stmt = select(ConversationThread).where(
                and_(
                    ConversationThread.status == ConversationStatus.ACTIVE,
                    ConversationThread.last_activity_at < cutoff_time
                )
            )
            
            result = await self.db_session.execute(stmt)
            expired_threads = result.scalars().all()
            
            cleanup_count = 0
            
            for thread in expired_threads:
                # Mark as timed out instead of deleting
                thread.status = ConversationStatus.TIMEOUT
                thread.completed_at = datetime.utcnow()
                cleanup_count += 1
            
            await self.db_session.commit()
            
            logger.info(f"Cleaned up {cleanup_count} expired conversations")
            
            return cleanup_count
            
        except Exception as e:
            await self.db_session.rollback()
            logger.error(f"Failed to cleanup expired conversations: {str(e)}")
            return 0
    
    async def delete_conversation_thread(
        self,
        thread_id: str,
        user_id: str
    ) -> bool:
        """Delete conversation thread and all related data."""
        
        try:
            # Verify ownership
            thread = await self.get_conversation_thread(thread_id)
            if not thread or thread.user_id != user_id:
                return False
            
            # Delete from LangGraph checkpointer
            try:
                langgraph_thread_id = f"conv_{thread_id}"
                # Note: PostgresSaver doesn't have a direct delete method
                # We would need to implement manual cleanup if required
            except Exception as e:
                logger.warning(f"Failed to cleanup LangGraph data: {str(e)}")
            
            # Delete database record (cascade will handle messages and files)
            stmt = delete(ConversationThread).where(
                ConversationThread.id == thread.id
            )
            
            result = await self.db_session.execute(stmt)
            await self.db_session.commit()
            
            logger.info(f"Deleted conversation thread {thread_id}")
            
            return result.rowcount > 0
            
        except Exception as e:
            await self.db_session.rollback()
            logger.error(f"Failed to delete conversation thread: {str(e)}")
            return False
    
    # ==================== ANALYTICS AND REPORTING ====================
    
    async def get_conversation_statistics(
        self,
        user_id: Optional[str] = None,
        days: int = 30
    ) -> Dict[str, Any]:
        """Get conversation statistics."""
        
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            # Base query
            base_stmt = select(ConversationThread).where(
                ConversationThread.created_at >= cutoff_date
            )
            
            if user_id:
                base_stmt = base_stmt.where(ConversationThread.user_id == user_id)
            
            # Get all threads
            result = await self.db_session.execute(base_stmt)
            threads = result.scalars().all()
            
            # Calculate statistics
            total_conversations = len(threads)
            completed_conversations = sum(1 for t in threads if t.status == ConversationStatus.COMPLETED)
            active_conversations = sum(1 for t in threads if t.status == ConversationStatus.ACTIVE)
            failed_conversations = sum(1 for t in threads if t.status == ConversationStatus.FAILED)
            
            # Calculate averages
            total_messages = sum(t.message_count for t in threads)
            total_tokens = sum(t.total_tokens_used for t in threads)
            total_cost = sum(t.estimated_cost_usd for t in threads)
            
            # Calculate completion rate
            completion_rate = (completed_conversations / total_conversations * 100) if total_conversations > 0 else 0
            
            # Calculate average duration
            completed_threads = [t for t in threads if t.duration_minutes is not None]
            avg_duration = sum(t.duration_minutes for t in completed_threads) / len(completed_threads) if completed_threads else 0
            
            statistics = {
                "total_conversations": total_conversations,
                "completed_conversations": completed_conversations,
                "active_conversations": active_conversations,
                "failed_conversations": failed_conversations,
                "completion_rate_percent": round(completion_rate, 2),
                "total_messages": total_messages,
                "avg_messages_per_conversation": round(total_messages / total_conversations, 2) if total_conversations > 0 else 0,
                "total_tokens_used": total_tokens,
                "avg_tokens_per_conversation": round(total_tokens / total_conversations, 2) if total_conversations > 0 else 0,
                "total_cost_usd": round(total_cost, 4),
                "avg_cost_per_conversation": round(total_cost / total_conversations, 4) if total_conversations > 0 else 0,
                "avg_duration_minutes": round(avg_duration, 2),
                "days_analyzed": days
            }
            
            return statistics
            
        except Exception as e:
            logger.error(f"Failed to get conversation statistics: {str(e)}")
            return {}
    
    async def get_user_conversation_history(
        self,
        user_id: str,
        include_messages: bool = False
    ) -> List[Dict[str, Any]]:
        """Get user conversation history with optional message details."""
        
        try:
            threads = await self.list_user_conversations(user_id, limit=100)
            
            history = []
            
            for thread in threads:
                thread_data = {
                    "thread_id": thread.langgraph_thread_id.replace("conv_", ""),
                    "title": thread.title,
                    "status": thread.status.value,
                    "current_stage": thread.current_stage,
                    "progress_percentage": thread.progress_percentage,
                    "created_at": thread.created_at,
                    "last_activity_at": thread.last_activity_at,
                    "completed_at": thread.completed_at,
                    "message_count": thread.message_count,
                    "duration_minutes": thread.duration_minutes
                }
                
                if include_messages:
                    messages = await self.get_conversation_messages(
                        thread.langgraph_thread_id.replace("conv_", ""),
                        limit=50
                    )
                    
                    thread_data["messages"] = [
                        {
                            "role": msg.role,
                            "content": msg.content[:200] + "..." if len(msg.content) > 200 else msg.content,
                            "message_type": msg.message_type,
                            "created_at": msg.created_at,
                            "agent_type": msg.agent_type
                        }
                        for msg in messages
                    ]
                
                history.append(thread_data)
            
            return history
            
        except Exception as e:
            logger.error(f"Failed to get user conversation history: {str(e)}")
            return []