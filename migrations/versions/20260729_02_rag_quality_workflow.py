"""Add RAG evaluation cases and unanswered-question review workflow."""

from alembic import op

revision = "20260729_02"
down_revision = "20260728_01"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE TABLE IF NOT EXISTS evaluation_cases (
            id BIGINT AUTO_INCREMENT PRIMARY KEY,
            run_id INT NOT NULL,
            case_key VARCHAR(120) NOT NULL,
            language VARCHAR(20),
            question TEXT NOT NULL,
            answerable BOOLEAN NOT NULL,
            passed BOOLEAN NOT NULL,
            retrieved_documents JSON,
            failure_reason VARCHAR(255),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (run_id) REFERENCES evaluation_runs(id) ON DELETE CASCADE,
            INDEX idx_evaluation_case_run (run_id, passed)
        )
    """)
    op.execute("""
        CREATE TABLE IF NOT EXISTS unanswered_questions (
            id BIGINT AUTO_INCREMENT PRIMARY KEY,
            conversation_id INT NULL,
            user_id INT NULL,
            question TEXT NOT NULL,
            normalized_question TEXT NOT NULL,
            language VARCHAR(20),
            intent VARCHAR(50),
            reason VARCHAR(80) NOT NULL,
            top_score DECIMAL(8,5),
            occurrences INT NOT NULL DEFAULT 1,
            status ENUM('open','planned','resolved','dismissed') NOT NULL DEFAULT 'open',
            resolution_note TEXT,
            first_seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            resolved_at TIMESTAMP NULL,
            FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE SET NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
            INDEX idx_unanswered_status (status, last_seen_at),
            INDEX idx_unanswered_normalized (normalized_question(191))
        )
    """)


def downgrade():
    op.drop_table("unanswered_questions")
    op.drop_table("evaluation_cases")
