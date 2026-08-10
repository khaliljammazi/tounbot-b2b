import sqlalchemy as sa
from alembic import op

revision = "20260808_03"
down_revision = "20260729_02"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE TABLE IF NOT EXISTS app_settings (
          setting_key VARCHAR(100) PRIMARY KEY,
          setting_value TEXT NOT NULL,
          updated_by INT NULL,
          updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
          FOREIGN KEY(updated_by) REFERENCES users(id) ON DELETE SET NULL
        )
    """)


def downgrade():
    op.drop_table("app_settings")
