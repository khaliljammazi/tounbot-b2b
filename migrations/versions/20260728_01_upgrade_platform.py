"""Add v1 platform, ingestion and message feedback structures."""

import sqlalchemy as sa
from alembic import op

revision = "20260728_01"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    inspector = sa.inspect(op.get_bind())
    knowledge_columns = {column["name"] for column in inspector.get_columns("knowledge_base")}
    if "content_hash" not in knowledge_columns:
        op.add_column("knowledge_base", sa.Column("content_hash", sa.CHAR(64), nullable=True))
    if "is_active" not in knowledge_columns:
        op.add_column(
            "knowledge_base",
            sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=True),
        )
    if "source_updated_at" not in knowledge_columns:
        op.add_column("knowledge_base", sa.Column("source_updated_at", sa.TIMESTAMP(), nullable=True))

    conversation_columns = {column["name"] for column in inspector.get_columns("conversations")}
    if "title" not in conversation_columns:
        op.add_column(
            "conversations",
            sa.Column(
                "title",
                sa.String(120),
                server_default=sa.text("'Nouvelle conversation'"),
                nullable=True,
            ),
        )
    op.execute("""
        CREATE TABLE IF NOT EXISTS message_feedback (
          id INT AUTO_INCREMENT PRIMARY KEY, message_id INT NOT NULL, user_id INT NOT NULL,
          category VARCHAR(40) NOT NULL, rating TINYINT NULL, comment TEXT,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
          CONSTRAINT fk_mf_message FOREIGN KEY(message_id) REFERENCES conversation_messages(id) ON DELETE CASCADE,
          CONSTRAINT fk_mf_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
          UNIQUE KEY uq_message_feedback_user(message_id,user_id))
    """)
    op.execute("""
        CREATE TABLE IF NOT EXISTS ingestion_runs (
          id INT AUTO_INCREMENT PRIMARY KEY, source VARCHAR(500) NOT NULL,
          status VARCHAR(20) NOT NULL, document_count INT DEFAULT 0,
          error_message TEXT, started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          finished_at TIMESTAMP NULL)
    """)
    op.execute("""
        CREATE TABLE IF NOT EXISTS scrape_runs (
          id INT AUTO_INCREMENT PRIMARY KEY, status VARCHAR(20) NOT NULL,
          discovered_count INT DEFAULT 0, scraped_count INT DEFAULT 0,
          output_path VARCHAR(500), error_message TEXT,
          started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          finished_at TIMESTAMP NULL)
    """)
    op.execute("""
        CREATE TABLE IF NOT EXISTS evaluation_runs (
          id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(120) NOT NULL,
          status VARCHAR(20) NOT NULL, metrics JSON,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, finished_at TIMESTAMP NULL)
    """)
    op.execute("""
        CREATE TABLE IF NOT EXISTS audit_events (
          id BIGINT AUTO_INCREMENT PRIMARY KEY, user_id INT NULL,
          action VARCHAR(100) NOT NULL, resource_type VARCHAR(80),
          resource_id VARCHAR(100), request_id VARCHAR(64), metadata JSON,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
          INDEX idx_audit_created(created_at),
          FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE SET NULL)
    """)


def downgrade():
    op.drop_table("audit_events")
    op.drop_table("evaluation_runs")
    op.drop_table("ingestion_runs")
    op.drop_table("scrape_runs")
    op.drop_table("message_feedback")
