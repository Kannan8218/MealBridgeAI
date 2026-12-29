"""Initial non-business schema probe and future app-object privileges."""
from alembic import op
import sqlalchemy as sa

revision = "0001_step05"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.execute("ALTER DEFAULT PRIVILEGES IN SCHEMA mealbridge "
               "GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO mealbridge_app")
    op.execute("ALTER DEFAULT PRIVILEGES IN SCHEMA mealbridge "
               "GRANT USAGE, SELECT ON SEQUENCES TO mealbridge_app")
    op.create_table("schema_probe",
                    sa.Column("id", sa.String(36), primary_key=True),
                    sa.Column("created_at", sa.DateTime(timezone=True),
                              nullable=False, server_default=sa.func.now()),
                    schema="mealbridge")


def downgrade():
    op.drop_table("schema_probe", schema="mealbridge")
    op.execute("ALTER DEFAULT PRIVILEGES IN SCHEMA mealbridge "
               "REVOKE SELECT, INSERT, UPDATE, DELETE ON TABLES FROM mealbridge_app")
    op.execute("ALTER DEFAULT PRIVILEGES IN SCHEMA mealbridge "
               "REVOKE USAGE, SELECT ON SEQUENCES FROM mealbridge_app")
