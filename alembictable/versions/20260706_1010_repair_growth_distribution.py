"""repair growth and distribution schema

Revision ID: 20260706_1010
Revises: 20260706_1000
Create Date: 2026-07-06 16:40:00.000000

"""
from typing import Sequence, Union

from alembic import op


revision: str = "20260706_1010"
down_revision: Union[str, None] = "20260706_1000"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TABLE user_wallet ADD COLUMN IF NOT EXISTS bonus_balance INTEGER")
    op.execute("UPDATE user_wallet SET bonus_balance = 0 WHERE bonus_balance IS NULL")
    op.execute("ALTER TABLE user_wallet ALTER COLUMN bonus_balance SET NOT NULL")

    op.execute(
        """
        CREATE TABLE IF NOT EXISTS user_invite_codes (
            id SERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES "user" (id),
            invite_code VARCHAR(32) NOT NULL,
            is_distributor INTEGER NOT NULL,
            created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL
        )
        """
    )
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint WHERE conname = 'uq_user_invite_codes_user_id'
            ) THEN
                ALTER TABLE user_invite_codes
                ADD CONSTRAINT uq_user_invite_codes_user_id UNIQUE (user_id);
            END IF;
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint WHERE conname = 'uq_user_invite_codes_invite_code'
            ) THEN
                ALTER TABLE user_invite_codes
                ADD CONSTRAINT uq_user_invite_codes_invite_code UNIQUE (invite_code);
            END IF;
        END $$;
        """
    )
    op.execute("CREATE INDEX IF NOT EXISTS ix_user_invite_codes_user_id ON user_invite_codes (user_id)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_user_invite_codes_invite_code ON user_invite_codes (invite_code)")
    op.execute(
        """
        INSERT INTO user_invite_codes (user_id, invite_code, is_distributor, created_at)
        SELECT u.id, 'AI' || upper(substr(md5(CAST(u.id AS TEXT) || u.email), 1, 8)), 0, CURRENT_TIMESTAMP
        FROM "user" AS u
        WHERE NOT EXISTS (
            SELECT 1 FROM user_invite_codes AS c WHERE c.user_id = u.id
        )
        """
    )

    op.execute(
        """
        CREATE TABLE IF NOT EXISTS invite_records (
            id SERIAL PRIMARY KEY,
            inviter_id INTEGER NOT NULL REFERENCES "user" (id),
            invitee_id INTEGER NOT NULL REFERENCES "user" (id),
            invite_code VARCHAR(32) NOT NULL,
            is_distributor INTEGER NOT NULL,
            created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL
        )
        """
    )
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint WHERE conname = 'uq_invite_records_invitee_id'
            ) THEN
                ALTER TABLE invite_records
                ADD CONSTRAINT uq_invite_records_invitee_id UNIQUE (invitee_id);
            END IF;
        END $$;
        """
    )
    op.execute("CREATE INDEX IF NOT EXISTS ix_invite_records_inviter_id ON invite_records (inviter_id)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_invite_records_invitee_id ON invite_records (invitee_id)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_invite_records_invite_code ON invite_records (invite_code)")

    op.execute(
        """
        CREATE TABLE IF NOT EXISTS reward_records (
            id SERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES "user" (id),
            reward_type VARCHAR(20) NOT NULL,
            amount INTEGER NOT NULL,
            source VARCHAR(80) NOT NULL,
            status VARCHAR(20) NOT NULL,
            created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL
        )
        """
    )
    op.execute("CREATE INDEX IF NOT EXISTS ix_reward_records_user_id ON reward_records (user_id)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_reward_records_reward_type ON reward_records (reward_type)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_reward_records_source ON reward_records (source)")


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_reward_records_source")
    op.execute("DROP INDEX IF EXISTS ix_reward_records_reward_type")
    op.execute("DROP INDEX IF EXISTS ix_reward_records_user_id")
    op.execute("DROP TABLE IF EXISTS reward_records")

    op.execute("DROP INDEX IF EXISTS ix_invite_records_invite_code")
    op.execute("DROP INDEX IF EXISTS ix_invite_records_invitee_id")
    op.execute("DROP INDEX IF EXISTS ix_invite_records_inviter_id")
    op.execute("DROP TABLE IF EXISTS invite_records")

    op.execute("DROP INDEX IF EXISTS ix_user_invite_codes_invite_code")
    op.execute("DROP INDEX IF EXISTS ix_user_invite_codes_user_id")
    op.execute("DROP TABLE IF EXISTS user_invite_codes")
    op.execute("ALTER TABLE user_wallet DROP COLUMN IF EXISTS bonus_balance")
