"""Add v1.2 threads support and LangGraph Store tables

Revision ID: 002
Revises: 001
Create Date: 2025-01-21 14:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = '002'
down_revision = '001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add v1.2 threads support and PostgresStore tables."""
    
    # Create thread status enum for v1.2
    thread_status_enum = sa.Enum(
        'INITIALIZED', 'WAITING_FOR_RESUME', 'PARSING_RESUME', 'ANALYZING_CONTENT',
        'GENERATING_SUGGESTIONS', 'WAITING_FOR_APPROVAL', 'APPLYING_CHANGES',
        'FINALIZING', 'COMPLETED', 'FAILED', 'PAUSED',
        name='threadstatus'
    )
    thread_status_enum.create(op.get_bind())
    
    # Create v1.2 thread records table (simplified schema)
    op.create_table(
        'thread_records',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, nullable=False,
                 default=sa.text('gen_random_uuid()')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                 server_default=sa.func.now(), index=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False,
                 server_default=sa.func.now(), index=True),
        
        # Core identifiers
        sa.Column('thread_id', sa.String(255), nullable=False, unique=True, index=True),
        sa.Column('user_id', sa.String(255), nullable=False, index=True),
        
        # Status and progress
        sa.Column('status', thread_status_enum, nullable=False, default='INITIALIZED', index=True),
        sa.Column('current_stage', sa.String(100), nullable=False, default='initialized', index=True),
        sa.Column('progress_percentage', sa.Float, nullable=False, default=0.0),
        sa.Column('is_active', sa.Boolean, nullable=False, default=True, index=True),
        
        # Thread state
        sa.Column('waiting_for_user', sa.Boolean, nullable=False, default=False, index=True),
        sa.Column('expected_user_input', sa.String(255), nullable=True),
        sa.Column('interrupted', sa.Boolean, nullable=False, default=False, index=True),
        sa.Column('interrupt_reason', sa.String(500), nullable=True),
        
        # Content
        sa.Column('job_description', sa.Text, nullable=True),
        sa.Column('user_preferences', postgresql.JSON, nullable=False, default='{}'),
        sa.Column('workflow_config', postgresql.JSON, nullable=False, default='{}'),
        
        # Metrics
        sa.Column('message_count', sa.Integer, nullable=False, default=0),
        sa.Column('error_count', sa.Integer, nullable=False, default=0),
        sa.Column('last_error_message', sa.Text, nullable=True),
        
        # Timing
        sa.Column('last_activity_at', sa.DateTime(timezone=True), nullable=False,
                 default=sa.func.now(), index=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
    )
    
    # Create indexes for thread records
    op.create_index('ix_thread_user_status', 'thread_records', ['user_id', 'status'])
    op.create_index('ix_thread_activity', 'thread_records', ['last_activity_at', 'is_active'])
    op.create_index('ix_thread_stage', 'thread_records', ['current_stage', 'waiting_for_user'])
    
    # Create thread messages table (simplified for v1.2)
    op.create_table(
        'thread_messages',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, nullable=False,
                 default=sa.text('gen_random_uuid()')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                 server_default=sa.func.now(), index=True),
        
        # Thread reference
        sa.Column('thread_id', sa.String(255), nullable=False, index=True),
        sa.Column('sequence_number', sa.Integer, nullable=False),
        
        # Message content
        sa.Column('role', sa.String(20), nullable=False, index=True),  # user, assistant, supervisor, worker, system
        sa.Column('content', sa.Text, nullable=False),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, default=sa.func.now()),
        
        # Worker information
        sa.Column('worker_type', sa.String(50), nullable=True, index=True),  # bullet_polisher, ats_matcher, etc.
        sa.Column('command_type', sa.String(50), nullable=True, index=True), # parse_resume, polish_bullets, etc.
        
        # Metadata
        sa.Column('metadata', postgresql.JSON, nullable=False, default='{}'),
        sa.Column('requires_user_input', sa.Boolean, nullable=False, default=False, index=True),
        sa.Column('expected_input_type', sa.String(100), nullable=True),
    )
    
    # Create indexes for thread messages
    op.create_index('ix_thread_message_sequence', 'thread_messages', 
                   ['thread_id', 'sequence_number'], unique=True)
    op.create_index('ix_thread_message_role', 'thread_messages', ['role', 'worker_type'])
    
    # Create LangGraph Store tables (PostgresStore support)
    op.create_table(
        'store',
        sa.Column('namespace', sa.String(255), primary_key=True, nullable=False),
        sa.Column('key', sa.String(255), primary_key=True, nullable=False),
        sa.Column('value', postgresql.JSON, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                 default=sa.func.now(), index=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False,
                 default=sa.func.now(), index=True),
    )
    
    # Create indexes for store
    op.create_index('ix_store_namespace', 'store', ['namespace', 'created_at'])
    op.create_index('ix_store_updated', 'store', ['updated_at'])
    
    # Create Worker execution tracking table
    op.create_table(
        'worker_executions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, nullable=False,
                 default=sa.text('gen_random_uuid()')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                 server_default=sa.func.now(), index=True),
        
        # Execution context
        sa.Column('thread_id', sa.String(255), nullable=False, index=True),
        sa.Column('worker_type', sa.String(50), nullable=False, index=True),
        sa.Column('command_type', sa.String(50), nullable=False, index=True),
        
        # Execution details
        sa.Column('execution_start', sa.DateTime(timezone=True), nullable=False),
        sa.Column('execution_end', sa.DateTime(timezone=True), nullable=True),
        sa.Column('duration_ms', sa.Integer, nullable=True),
        sa.Column('status', sa.String(20), nullable=False, default='running', index=True), # running, completed, failed
        
        # Results
        sa.Column('input_data', postgresql.JSON, nullable=True),
        sa.Column('output_data', postgresql.JSON, nullable=True),
        sa.Column('error_message', sa.Text, nullable=True),
        
        # Metrics
        sa.Column('tokens_used', sa.Integer, nullable=True),
        sa.Column('cost_usd', sa.Float, nullable=True),
    )
    
    # Create indexes for worker executions
    op.create_index('ix_worker_thread_type', 'worker_executions', ['thread_id', 'worker_type'])
    op.create_index('ix_worker_status_time', 'worker_executions', ['status', 'created_at'])
    op.create_index('ix_worker_performance', 'worker_executions', ['duration_ms', 'tokens_used'])


def downgrade() -> None:
    """Remove v1.2 threads support and LangGraph Store tables."""
    
    # Drop tables in reverse order
    op.drop_table('worker_executions')
    op.drop_table('store')
    op.drop_table('thread_messages')
    op.drop_table('thread_records')
    
    # Drop custom enum
    thread_status_enum = sa.Enum(name='threadstatus')
    thread_status_enum.drop(op.get_bind())