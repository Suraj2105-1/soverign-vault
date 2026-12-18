"""Initial Sovereign Vault schema.

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-18
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "dids",
        sa.Column("did", sa.String(length=128), nullable=False),
        sa.Column("controller", sa.String(length=64), nullable=False),
        sa.Column("ipfs_pointer", sa.String(length=128), nullable=False),
        sa.Column("revoked", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("did"),
    )

    op.create_table(
        "revocation_allocations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("status_list_id", sa.String(length=80), nullable=False),
        sa.Column("status_index", sa.Integer(), nullable=False),
        sa.Column("credential_id", sa.String(length=128), nullable=True),
        sa.Column("revoked", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("allocated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("status_list_id", "status_index", name="uq_revocation_allocation_slot"),
    )
    op.create_index("ix_revocation_allocations_status_list_id", "revocation_allocations", ["status_list_id"])

    op.create_table(
        "credentials",
        sa.Column("id", sa.String(length=128), nullable=False),
        sa.Column("issuer_did", sa.String(length=128), nullable=False),
        sa.Column("holder_did", sa.String(length=128), nullable=False),
        sa.Column("portal_type", sa.String(length=64), nullable=True),
        sa.Column("credential_hash", sa.String(length=80), nullable=False),
        sa.Column("status_list_id", sa.String(length=80), nullable=False),
        sa.Column("status_index", sa.Integer(), nullable=False),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("status_list_id", "status_index", name="uq_credential_status_slot"),
    )
    op.create_index("ix_credentials_holder_did", "credentials", ["holder_did"])
    op.create_index("ix_credentials_credential_hash", "credentials", ["credential_hash"])

    op.create_table(
        "verifications",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("proof_type", sa.Integer(), nullable=False),
        sa.Column("holder_did", sa.String(length=128), nullable=False),
        sa.Column("credential_hash", sa.String(length=80), nullable=False),
        sa.Column("nonce", sa.String(length=66), nullable=False),
        sa.Column("tx_hash", sa.String(length=80), nullable=True),
        sa.Column("block_number", sa.Integer(), nullable=True),
        sa.Column("gas_used", sa.String(length=32), nullable=True),
        sa.Column("success", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("nonce", name="uq_verifications_nonce"),
    )
    op.create_index("ix_verifications_holder_did", "verifications", ["holder_did"])

    op.create_table(
        "chain_events",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("source", sa.String(length=16), nullable=False, server_default="chain"),
        sa.Column("event_type", sa.String(length=96), nullable=False),
        sa.Column("tx_hash", sa.String(length=80), nullable=True),
        sa.Column("log_index", sa.Integer(), nullable=True),
        sa.Column("block_number", sa.Integer(), nullable=True),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_chain_events_event_type", "chain_events", ["event_type"])
    op.create_index("ix_chain_events_tx_hash", "chain_events", ["tx_hash"])
    op.create_index("ix_chain_events_block_number", "chain_events", ["block_number"])

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("category", sa.String(length=32), nullable=False, server_default="verification"),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "indexer_cursors",
        sa.Column("name", sa.String(length=64), nullable=False),
        sa.Column("block_number", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("name"),
    )

    op.create_table(
        "encrypted_state",
        sa.Column("name", sa.String(length=64), nullable=False),
        sa.Column("blob", sa.JSON(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("name"),
    )


def downgrade() -> None:
    op.drop_table("encrypted_state")
    op.drop_table("indexer_cursors")
    op.drop_table("audit_logs")
    op.drop_index("ix_chain_events_block_number", table_name="chain_events")
    op.drop_index("ix_chain_events_tx_hash", table_name="chain_events")
    op.drop_index("ix_chain_events_event_type", table_name="chain_events")
    op.drop_table("chain_events")
    op.drop_index("ix_verifications_holder_did", table_name="verifications")
    op.drop_table("verifications")
    op.drop_index("ix_credentials_credential_hash", table_name="credentials")
    op.drop_index("ix_credentials_holder_did", table_name="credentials")
    op.drop_table("credentials")
    op.drop_index("ix_revocation_allocations_status_list_id", table_name="revocation_allocations")
    op.drop_table("revocation_allocations")
    op.drop_table("dids")
