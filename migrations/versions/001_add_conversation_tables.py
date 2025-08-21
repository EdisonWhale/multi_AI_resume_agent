"""Add conversation tables for dialogue system

Revision ID: 001
Revises: 
Create Date: 2025-01-21 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create conversation and LangGraph tables."""
    
    # Create conversation status enum
    conversation_status_enum = sa.Enum(
        'ACTIVE', 'PAUSED', 'COMPLETED', 'FAILED', 'TIMEOUT', 'CANCELLED',
        name='conversationstatus'
    )
    conversation_status_enum.create(op.get_bind())
    
    # Create conversation threads table
    op.create_table(
        'conversation_threads',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, nullable=False, 
                 default=sa.text('gen_random_uuid()')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, 
                 server_default=sa.func.now(), index=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, 
                 server_default=sa.func.now(), index=True),
        
        # Core fields
        sa.Column('user_id', sa.String(255), nullable=False, index=True),
        sa.Column('langgraph_thread_id', sa.String(255), nullable=False, unique=True, index=True),
        sa.Column('workflow_id', postgresql.UUID(as_uuid=True), nullable=True, index=True),
        
        # Metadata
        sa.Column('title', sa.String(500), nullable=True),
        sa.Column('description', sa.Text, nullable=True),
        
        # Status
        sa.Column('status', conversation_status_enum, nullable=False, default='ACTIVE', index=True),
        sa.Column('current_stage', sa.String(100), nullable=False, default='initialization', index=True),
        sa.Column('progress_percentage', sa.Float, nullable=False, default=0.0),
        sa.Column('completed_stages', postgresql.JSON, nullable=False, default='[]'),
        
        # Interaction state
        sa.Column('waiting_for_user', sa.Boolean, nullable=False, default=False, index=True),
        sa.Column('expected_user_input', sa.String(255), nullable=True),
        sa.Column('last_user_intent', sa.String(100), nullable=True),
        
        # Timing
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True, index=True),
        sa.Column('last_activity_at', sa.DateTime(timezone=True), nullable=False, 
                 default=sa.func.now(), index=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('timeout_at', sa.DateTime(timezone=True), nullable=True),
        
        # Configuration
        sa.Column('user_preferences', postgresql.JSON, nullable=False, default='{}'),
        sa.Column('conversation_config', postgresql.JSON, nullable=False, default='{}'),
        sa.Column('auto_apply_patches', sa.Boolean, nullable=False, default=False),
        
        # Content
        sa.Column('uploaded_filename', sa.String(500), nullable=True),
        sa.Column('job_description', sa.Text, nullable=True),
        
        # Metrics
        sa.Column('message_count', sa.Integer, nullable=False, default=0),
        sa.Column('user_message_count', sa.Integer, nullable=False, default=0),
        sa.Column('agent_message_count', sa.Integer, nullable=False, default=0),
        sa.Column('total_tokens_used', sa.Integer, nullable=False, default=0),
        sa.Column('estimated_cost_usd', sa.Float, nullable=False, default=0.0),
        sa.Column('user_satisfaction_score', sa.Float, nullable=True),
        
        # Error tracking
        sa.Column('error_count', sa.Integer, nullable=False, default=0),
        sa.Column('last_error_message', sa.Text, nullable=True),
        sa.Column('recovery_attempts', sa.Integer, nullable=False, default=0),
        
        # Foreign key constraint (will be added when workflows table exists)
        # sa.ForeignKeyConstraint(['workflow_id'], ['workflows.id'], ondelete='SET NULL'),
    )
    
    # Create indexes for conversation threads
    op.create_index('ix_conversation_user_status', 'conversation_threads', ['user_id', 'status'])
    op.create_index('ix_conversation_activity', 'conversation_threads', ['last_activity_at', 'status'])
    op.create_index('ix_conversation_stage', 'conversation_threads', ['current_stage', 'waiting_for_user'])
    op.create_index('ix_conversation_performance', 'conversation_threads', ['total_tokens_used', 'estimated_cost_usd'])
    
    # Create conversation messages table
    op.create_table(
        'conversation_messages',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, nullable=False,
                 default=sa.text('gen_random_uuid()')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                 server_default=sa.func.now(), index=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False,
                 server_default=sa.func.now(), index=True),
        
        # Parent reference
        sa.Column('thread_id', postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column('sequence_number', sa.Integer, nullable=False),
        
        # Message content
        sa.Column('role', sa.String(20), nullable=False, index=True),
        sa.Column('content', sa.Text, nullable=False),
        sa.Column('message_type', sa.String(50), nullable=False, default='text', index=True),
        
        # Agent information
        sa.Column('agent_type', sa.String(50), nullable=True, index=True),
        sa.Column('agent_name', sa.String(100), nullable=True),
        
        # Metadata
        sa.Column('metadata', postgresql.JSON, nullable=False, default='{}'),
        
        # Interaction
        sa.Column('requires_user_input', sa.Boolean, nullable=False, default=False, index=True),
        sa.Column('expected_input_type', sa.String(100), nullable=True),
        
        # Progress
        sa.Column('progress_percentage', sa.Float, nullable=True),
        sa.Column('processing_status', sa.String(50), nullable=True),
        
        # Performance
        sa.Column('tokens_used', sa.Integer, nullable=True),
        sa.Column('cost_usd', sa.Float, nullable=True),
        sa.Column('response_time_ms', sa.Integer, nullable=True),
        
        # Error info
        sa.Column('has_error', sa.Boolean, nullable=False, default=False, index=True),
        sa.Column('error_message', sa.Text, nullable=True),
        
        # User feedback
        sa.Column('user_rating', sa.Integer, nullable=True),
        sa.Column('user_feedback', sa.Text, nullable=True),
        
        # Foreign key
        sa.ForeignKeyConstraint(['thread_id'], ['conversation_threads.id'], ondelete='CASCADE'),
    )
    
    # Create indexes for messages
    op.create_index('ix_message_thread_sequence', 'conversation_messages', 
                   ['thread_id', 'sequence_number'], unique=True)
    op.create_index('ix_message_role_type', 'conversation_messages', ['role', 'message_type'])
    op.create_index('ix_message_agent', 'conversation_messages', ['agent_type', 'agent_name'])
    op.create_index('ix_message_interaction', 'conversation_messages', 
                   ['requires_user_input', 'expected_input_type'])
    
    # Create conversation files table
    op.create_table(
        'conversation_files',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, nullable=False,
                 default=sa.text('gen_random_uuid()')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                 server_default=sa.func.now(), index=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False,
                 server_default=sa.func.now(), index=True),
        
        # Parent reference
        sa.Column('thread_id', postgresql.UUID(as_uuid=True), nullable=False, index=True),
        
        # File info
        sa.Column('filename', sa.String(500), nullable=False),
        sa.Column('original_filename', sa.String(500), nullable=False),
        sa.Column('file_size_bytes', sa.Integer, nullable=False),
        sa.Column('mime_type', sa.String(100), nullable=False),
        
        # Content
        sa.Column('file_content', sa.LargeBinary, nullable=True),
        sa.Column('storage_path', sa.String(1000), nullable=True),
        sa.Column('storage_bucket', sa.String(255), nullable=True),
        
        # Processing
        sa.Column('processing_status', sa.String(50), nullable=False, default='uploaded', index=True),
        sa.Column('processing_result', postgresql.JSON, nullable=True),
        sa.Column('file_metadata', postgresql.JSON, nullable=False, default='{}'),
        
        # Foreign key
        sa.ForeignKeyConstraint(['thread_id'], ['conversation_threads.id'], ondelete='CASCADE'),
    )
    
    # Create indexes for files
    op.create_index('ix_file_thread_name', 'conversation_files', ['thread_id', 'filename'])
    op.create_index('ix_file_processing', 'conversation_files', ['processing_status', 'created_at'])
    op.create_index('ix_file_size_type', 'conversation_files', ['file_size_bytes', 'mime_type'])
    
    # Create LangGraph checkpoint tables for PostgresSaver
    op.create_table(
        'checkpoints',
        sa.Column('thread_id', sa.String(255), primary_key=True, nullable=False),
        sa.Column('checkpoint_ns', sa.String(255), primary_key=True, nullable=False, default=''),
        sa.Column('checkpoint_id', sa.String(255), primary_key=True, nullable=False),
        sa.Column('parent_checkpoint_id', sa.String(255), nullable=True),
        sa.Column('checkpoint', postgresql.JSON, nullable=False),
        sa.Column('metadata', postgresql.JSON, nullable=False, default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, 
                 default=sa.func.now(), index=True),
    )
    
    # Create indexes for checkpoints
    op.create_index('ix_checkpoint_thread', 'checkpoints', ['thread_id', 'created_at'])
    op.create_index('ix_checkpoint_parent', 'checkpoints', ['parent_checkpoint_id'])
    
    # Create LangGraph writes table
    op.create_table(
        'checkpoint_writes',
        sa.Column('thread_id', sa.String(255), primary_key=True, nullable=False),
        sa.Column('checkpoint_ns', sa.String(255), primary_key=True, nullable=False, default=''),
        sa.Column('checkpoint_id', sa.String(255), primary_key=True, nullable=False),
        sa.Column('task_id', sa.String(255), primary_key=True, nullable=False),
        sa.Column('idx', sa.Integer, primary_key=True, nullable=False),
        sa.Column('channel', sa.String(255), nullable=False),
        sa.Column('type', sa.String(100), nullable=False),
        sa.Column('value', postgresql.JSON, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                 default=sa.func.now(), index=True),
    )
    
    # Create indexes for writes
    op.create_index('ix_write_thread_checkpoint', 'checkpoint_writes', 
                   ['thread_id', 'checkpoint_id'])
    op.create_index('ix_write_channel', 'checkpoint_writes', ['channel', 'type'])


def downgrade() -> None:
    """Drop conversation and LangGraph tables."""
    
    # Drop tables in reverse order
    op.drop_table('checkpoint_writes')
    op.drop_table('checkpoints')
    op.drop_table('conversation_files')
    op.drop_table('conversation_messages')
    op.drop_table('conversation_threads')
    
    # Drop custom enum
    conversation_status_enum = sa.Enum(name='conversationstatus')
    conversation_status_enum.drop(op.get_bind())