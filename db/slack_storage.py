from __future__ import annotations

import logging
import os
from datetime import datetime, timezone
from typing import Optional

import pymysql

logger = logging.getLogger(__name__)


def _mysql_connect() -> pymysql.connections.Connection:
    """Create a MySQL connection using Cloud SQL socket or TCP.

    Cloud Run + Cloud SQL typically mounts a socket at:
      /cloudsql/<INSTANCE_CONNECTION_NAME>
    """

    db_host = os.environ.get("DB_HOST")
    db_instance = os.environ.get("DB_INSTANCE_CONNECTION_NAME")

    if not db_host and db_instance:
        db_host = f"/cloudsql/{db_instance}"

    user = os.environ.get("DB_USER")
    password = os.environ.get("DB_PASSWORD")
    db_name = os.environ.get("DB_NAME")
    port = int(os.environ.get("DB_PORT", "3306"))

    # If DB isn't configured, skip hard-failing (helps local runs).
    if not (user and password and db_name and db_host):
        raise RuntimeError(
            "Database not configured. Required: DB_HOST (or DB_INSTANCE_CONNECTION_NAME), DB_USER, DB_PASSWORD, DB_NAME."
        )

    if db_host.startswith("/"):
        # Unix socket mode: host should be socket path.
        return pymysql.connect(
            unix_socket=db_host,
            user=user,
            password=password,
            database=db_name,
            charset="utf8mb4",
            autocommit=True,
            cursorclass=pymysql.cursors.DictCursor,
        )

    return pymysql.connect(
        host=db_host,
        port=port,
        user=user,
        password=password,
        database=db_name,
        charset="utf8mb4",
        autocommit=True,
        cursorclass=pymysql.cursors.DictCursor,
    )


def init_slack_notifications_table() -> None:
    """Create the table used to store Slack notification fields."""

    if not (
        os.environ.get("DB_HOST")
        or os.environ.get("DB_INSTANCE_CONNECTION_NAME")
    ):
        # DB not wired; safe no-op.
        logger.info("DB_HOST/DB_INSTANCE_CONNECTION_NAME not set; skipping table init.")
        return

    if not (
        os.environ.get("DB_USER")
        and os.environ.get("DB_PASSWORD")
        and os.environ.get("DB_NAME")
    ):
        logger.info("DB_USER/DB_PASSWORD/DB_NAME not set; skipping table init.")
        return

    table = os.environ.get("DB_TABLE", "slack_notifications")

    create_sql = f"""
    CREATE TABLE IF NOT EXISTS `{table}` (
      `id` BIGINT NOT NULL AUTO_INCREMENT,
      `repo` VARCHAR(255) NOT NULL,
      `branch` VARCHAR(255) NOT NULL,
      `creator` VARCHAR(255) NOT NULL,
      `message` TEXT NOT NULL,
      `status` VARCHAR(32) NOT NULL,
      `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
      PRIMARY KEY (`id`),
      KEY `idx_repo_branch` (`repo`, `branch`)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """

    conn: Optional[pymysql.connections.Connection] = None
    try:
        conn = _mysql_connect()
        with conn.cursor() as cur:
            cur.execute(create_sql)
        logger.info("Ensured slack notifications table exists: %s", table)
    finally:
        if conn:
            conn.close()


def insert_slack_notification(
    *,
    repo: str,
    branch: str,
    creator: str,
    message: str,
    status: str,
) -> int:
    """Insert a Slack notification row and return inserted id.

    This should only be called when Slack delivery succeeded.
    """

    table = os.environ.get("DB_TABLE", "slack_notifications")
    insert_sql = f"""
      INSERT INTO `{table}` (`repo`, `branch`, `creator`, `message`, `status`)
      VALUES (%s, %s, %s, %s, %s)
    """

    conn: Optional[pymysql.connections.Connection] = None
    try:
        conn = _mysql_connect()
        with conn.cursor() as cur:
            cur.execute(insert_sql, (repo, branch, creator, message, status))
            # autocommit=True, so insert is immediately persisted
            inserted_id = int(cur.lastrowid)
            logger.info(
                "Inserted Slack notification into %s (id=%s, repo=%s, branch=%s)",
                table,
                inserted_id,
                repo,
                branch,
            )
            return inserted_id
    finally:
        if conn:
            conn.close()

