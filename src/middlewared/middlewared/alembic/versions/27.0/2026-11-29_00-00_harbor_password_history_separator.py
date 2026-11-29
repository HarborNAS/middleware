"""Repair password history separators written by user.set_password.

Revision ID: hbn_pwdhist_27
Revises: 3fc58b28ce77
"""
from alembic import op
from sqlalchemy import text

from middlewared.utils.pwenc import decrypt, encrypt


revision = 'hbn_pwdhist_27'
down_revision = '3fc58b28ce77'
branch_labels = None
depends_on = None


def normalize_history(history: str) -> str:
    # Commas never occur in crypt hashes. Every reader splits on whitespace,
    # so remove the separators previously written by user.set_password.
    return ' '.join(history.replace(',', ' ').split())


def upgrade():
    conn = op.get_bind()
    rows = conn.execute(text(
        'SELECT id, bsdusr_password_history FROM account_bsdusers'
    )).mappings().all()
    for row in rows:
        if not (history := decrypt(row['bsdusr_password_history'])):
            continue
        normalized = normalize_history(history)
        if normalized != history:
            conn.execute(
                text('UPDATE account_bsdusers SET bsdusr_password_history = :history WHERE id = :id'),
                {'history': encrypt(normalized), 'id': row['id']},
            )


def downgrade():
    # This repair is safe for old code and intentionally not re-corrupted.
    pass
