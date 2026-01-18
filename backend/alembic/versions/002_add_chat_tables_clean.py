"""Add chat tables for MCP-powered chatbot - Clean migration

Revision ID: 002
Revises: 001
Create Date: 2026-01-13 00:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '002'
down_revision: Union[str, None] = '001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create chat_sessions table
    op.create_table('chat_sessions',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('user_id', sqlmodel.sql.sqltypes.AutoString(length=255), nullable=False),
        sa.Column('title', sqlmodel.sql.sqltypes.AutoString(length=200), nullable=False),
        sa.Column('description', sqlmodel.sql.sqltypes.AutoString(length=500), nullable=True),
        sa.Column('model_used', sqlmodel.sql.sqltypes.AutoString(length=100), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_chat_sessions_user_id'), 'chat_sessions', ['user_id'], unique=False)

    # Create chat_messages table
    op.create_table('chat_messages',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('session_id', sa.Uuid(), nullable=False),
        sa.Column('role', sqlmodel.sql.sqltypes.AutoString(length=20), nullable=False),
        sa.Column('content', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column('token_count', sa.Integer(), nullable=True),
        sa.Column('model_used', sqlmodel.sql.sqltypes.AutoString(length=100), nullable=True),
        sa.Column('parent_message_id', sa.Uuid(), nullable=True),
        sa.Column('timestamp', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['parent_message_id'], ['chat_messages.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['session_id'], ['chat_sessions.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_chatmessage_role', 'chat_messages', ['role'], unique=False)
    op.create_index('idx_chatmessage_session_timestamp', 'chat_messages', ['session_id', 'timestamp'], unique=False)
    op.create_index(op.f('ix_chat_messages_session_id'), 'chat_messages', ['session_id'], unique=False)

    # Create mcp_tool_invocations table
    op.create_table('mcp_tool_invocations',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('session_id', sa.Uuid(), nullable=False),
        sa.Column('message_id', sa.Uuid(), nullable=True),
        sa.Column('tool_name', sqlmodel.sql.sqltypes.AutoString(length=100), nullable=False),
        sa.Column('input_params', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column('result', sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column('status', sqlmodel.sql.sqltypes.AutoString(length=20), nullable=False),
        sa.Column('error_message', sqlmodel.sql.sqltypes.AutoString(length=1000), nullable=True),
        sa.Column('execution_start_time', sa.DateTime(), nullable=False),
        sa.Column('execution_end_time', sa.DateTime(), nullable=True),
        sa.Column('duration_ms', sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(['message_id'], ['chat_messages.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['session_id'], ['chat_sessions.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_mcp_invocation_status', 'mcp_tool_invocations', ['status'], unique=False)
    op.create_index('idx_mcp_invocation_tool_name', 'mcp_tool_invocations', ['tool_name'], unique=False)
    op.create_index(op.f('ix_mcp_tool_invocations_session_id'), 'mcp_tool_invocations', ['session_id'], unique=False)


def downgrade() -> None:
    # Drop mcp_tool_invocations table
    op.drop_index(op.f('ix_mcp_tool_invocations_session_id'), table_name='mcp_tool_invocations')
    op.drop_index('idx_mcp_invocation_tool_name', table_name='mcp_tool_invocations')
    op.drop_index('idx_mcp_invocation_status', table_name='mcp_tool_invocations')
    op.drop_table('mcp_tool_invocations')

    # Drop chat_messages table
    op.drop_index(op.f('ix_chat_messages_session_id'), table_name='chat_messages')
    op.drop_index('idx_chatmessage_session_timestamp', table_name='chat_messages')
    op.drop_index('idx_chatmessage_role', table_name='chat_messages')
    op.drop_table('chat_messages')

    # Drop chat_sessions table
    op.drop_index(op.f('ix_chat_sessions_user_id'), table_name='chat_sessions')
    op.drop_table('chat_sessions')