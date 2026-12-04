"""Add storage_key and checksum to upload_sessions

Revision ID: 53b770907e93
Revises: 20261204_003
Create Date: 2026-12-04 22:08:26.105059

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '53b770907e93'
down_revision: Union[str, None] = '20261204_003'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "sqlite":
        bind.exec_driver_sql("PRAGMA foreign_keys=OFF")
    try:
        with op.batch_alter_table("upload_sessions") as batch_op:
            batch_op.add_column(sa.Column("storage_key", sa.Text(), nullable=True))
            batch_op.add_column(sa.Column("checksum", sa.String(64), nullable=True))
    finally:
        if bind.dialect.name == "sqlite":
            bind.exec_driver_sql("PRAGMA foreign_keys=ON")


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "sqlite":
        bind.exec_driver_sql("PRAGMA foreign_keys=OFF")
    try:
        with op.batch_alter_table("upload_sessions") as batch_op:
            batch_op.drop_column("checksum")
            batch_op.drop_column("storage_key")
    finally:
        if bind.dialect.name == "sqlite":
            bind.exec_driver_sql("PRAGMA foreign_keys=ON")
