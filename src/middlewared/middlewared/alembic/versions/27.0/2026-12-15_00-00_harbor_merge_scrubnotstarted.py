"""Merge Harbor 26.04 ScrubNotStarted migration with TrueNAS 27.0.0 head.

HarborOS Nexus RC4/RC4.2 branched from upstream master on 2026-03-14 and
therefore carries revision 3fc58b28ce77 (2026-03-09_19-16_ScrubNotStarted.py),
whose parent is f3b4b0f4b0cf. TrueNAS TS-27.0.0 branched from f3b4b0f4b0cf
without 3fc58b28ce77 and ends at 79a86ae1256e.

Keeping 27.0/2026-03-09_19-16_ScrubNotStarted.py alongside this merge revision
allows both fresh TS-27.0.0 installs and existing RC4/RC4.2 upgrades to converge
cleanly to a single alembic head.

Revision ID: 9c42e2700001
Revises: 3fc58b28ce77, 79a86ae1256e
Create Date: 2026-12-15 00:00:00.000000+00:00

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '9c42e2700001'
down_revision = ('3fc58b28ce77', '79a86ae1256e')
branch_labels = None
depends_on = None


def upgrade():
    pass


def downgrade():
    pass
