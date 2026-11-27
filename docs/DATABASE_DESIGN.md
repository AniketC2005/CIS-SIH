# SecureVault — Database Design

> **Version:** 1.0.0  
> **Last Updated:** 2026-11-26  
> **Stack:** SQLite 3 · SQLAlchemy 2.x (ORM) · Argon2 (password hashing)

---

## Table of Contents

1. [Database Overview](#1-database-overview)
2. [Entity-Relationship Diagram](#2-entity-relationship-diagram)
3. [Table Schemas](#3-table-schemas)
   - [users](#31-users)
   - [file_records](#32-file_records)
   - [activity_logs](#33-activity_logs)
   - [crypto_operations](#34-crypto_operations)
4. [Relationships](#4-relationships)
5. [SQLAlchemy Model Examples](#5-sqlalchemy-model-examples)
6. [Indexing Strategy](#6-indexing-strategy)
7. [Data Migration Notes](#7-data-migration-notes)
8. [Sample Queries](#8-sample-queries)

---

## 1. Database Overview

SecureVault uses **SQLite** as its embedded relational database engine, accessed through **SQLAlchemy 2.x** (the async-capable ORM layer). This combination provides:

| Property         | Detail                                                                 |
|------------------|------------------------------------------------------------------------|
| Engine           | SQLite 3 (file-based, zero-configuration)                             |
| ORM              | SQLAlchemy 2.x (declarative base, mapped columns)                     |
| DB file path     | `data/securevault.db` (configurable via `DATABASE_URL` env var)       |
| WAL mode         | Enabled (`PRAGMA journal_mode=WAL`) for concurrent read performance    |
| Foreign keys     | Enforced (`PRAGMA foreign_keys=ON`)                                   |
| Password hashing | Argon2id via `argon2-cffi`                                            |
| Migrations       | Alembic (schema versioning and upgrade scripts)                       |

### Why SQLite?

- No separate server process — ideal for single-node or offline deployments.
- Full ACID compliance with WAL mode supports multiple concurrent readers.
- Simple backup: copy the `.db` file.
- Easily swapped for PostgreSQL by changing the `DATABASE_URL` connection string; SQLAlchemy abstracts the dialect.

---

## 2. Entity-Relationship Diagram

```
┌─────────────────────────────────────┐
│               users                 │
│─────────────────────────────────────│
│ PK  id            INTEGER           │
│     username      VARCHAR(64)       │
│     email         VARCHAR(255)      │
│     password_hash VARCHAR(255)      │
│     created_at    DATETIME          │
│     last_login    DATETIME          │
│     is_active     BOOLEAN           │
└──────────────┬──────────────────────┘
               │  1
               │
       ┌───────┴──────────────────────────────────────────────┐
       │                                                        │
       │ N                                                      │ N
┌──────▼───────────────────────────┐  ┌────────────────────────▼──────────┐
│           file_records           │  │           activity_logs            │
│──────────────────────────────────│  │────────────────────────────────────│
│ PK  id             INTEGER       │  │ PK  id          INTEGER            │
│ FK  user_id        INTEGER ──────┘  │ FK  user_id     INTEGER ───────────┘
│     filename       VARCHAR(255)  │  │     action      VARCHAR(64)        │
│     original_name  VARCHAR(255)  │  │     details     TEXT               │
│     encrypted_path TEXT          │  │     ip_address  VARCHAR(45)        │
│     algorithm      VARCHAR(32)   │  │     timestamp   DATETIME           │
│     file_size      INTEGER       │  │     status      VARCHAR(16)        │
│     created_at     DATETIME      │  └───────────────────────────────────-┘
└──────────────────────────────────┘

       │ N  (also tied to users)
┌──────▼────────────────────────────┐
│         crypto_operations         │
│───────────────────────────────────│
│ PK  id             INTEGER        │
│ FK  user_id        INTEGER        │
│     operation_type VARCHAR(32)    │
│     algorithm      VARCHAR(32)    │
│     input_hash     VARCHAR(255)   │
│     created_at     DATETIME       │
└───────────────────────────────────┘
```

**Cardinality summary:**

```
users ──< file_records       (one user → many file records)
users ──< activity_logs      (one user → many activity log entries)
users ──< crypto_operations  (one user → many crypto operations)
```

---

## 3. Table Schemas

### 3.1 `users`

Stores registered accounts. Passwords are **never** stored in plaintext; only the Argon2id hash is persisted.

```sql
CREATE TABLE users (
    id            INTEGER      NOT NULL PRIMARY KEY AUTOINCREMENT,
    username      VARCHAR(64)  NOT NULL UNIQUE,
    email         VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,          -- Argon2id hash
    created_at    DATETIME     NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    last_login    DATETIME,
    is_active     BOOLEAN      NOT NULL DEFAULT 1
);
```

| Column          | Type         | Constraints          | Description                                |
|-----------------|--------------|----------------------|--------------------------------------------|
| `id`            | INTEGER      | PK, AUTOINCREMENT    | Surrogate primary key                      |
| `username`      | VARCHAR(64)  | NOT NULL, UNIQUE     | Display / login name (case-insensitive)    |
| `email`         | VARCHAR(255) | NOT NULL, UNIQUE     | Verified contact address                   |
| `password_hash` | VARCHAR(255) | NOT NULL             | Argon2id encoded hash string               |
| `created_at`    | DATETIME     | NOT NULL, DEFAULT    | Account creation timestamp (UTC)           |
| `last_login`    | DATETIME     | NULLABLE             | Timestamp of most recent successful login  |
| `is_active`     | BOOLEAN      | NOT NULL, DEFAULT 1  | Soft-delete / suspension flag              |

---

### 3.2 `file_records`

Tracks every file uploaded or encrypted by a user. `encrypted_path` points to the ciphertext on disk; the original filename is stored separately to enable safe renaming.

```sql
CREATE TABLE file_records (
    id             INTEGER      NOT NULL PRIMARY KEY AUTOINCREMENT,
    user_id        INTEGER      NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    filename       VARCHAR(255) NOT NULL,          -- stored (possibly UUID) filename
    original_name  VARCHAR(255) NOT NULL,          -- user-visible original filename
    encrypted_path TEXT         NOT NULL,          -- absolute path to ciphertext file
    algorithm      VARCHAR(32)  NOT NULL,          -- e.g. AES-256-GCM, ChaCha20-Poly1305
    file_size      INTEGER      NOT NULL,          -- size of plaintext in bytes
    created_at     DATETIME     NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
```

| Column           | Type         | Constraints       | Description                              |
|------------------|--------------|-------------------|------------------------------------------|
| `id`             | INTEGER      | PK, AUTOINCREMENT | Surrogate primary key                    |
| `user_id`        | INTEGER      | FK → users(id)    | Owning user                              |
| `filename`       | VARCHAR(255) | NOT NULL          | Internal stored filename (UUID-based)    |
| `original_name`  | VARCHAR(255) | NOT NULL          | Original user-supplied filename          |
| `encrypted_path` | TEXT         | NOT NULL          | Filesystem path to the encrypted file   |
| `algorithm`      | VARCHAR(32)  | NOT NULL          | Encryption algorithm used                |
| `file_size`      | INTEGER      | NOT NULL          | Plaintext file size in bytes             |
| `created_at`     | DATETIME     | NOT NULL, DEFAULT | Record creation timestamp (UTC)          |

---

### 3.3 `activity_logs`

Immutable audit trail. Every user action (login, upload, decrypt, delete, etc.) appends a row. Rows are **never updated or deleted** in normal operation.

```sql
CREATE TABLE activity_logs (
    id         INTEGER     NOT NULL PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER     NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    action     VARCHAR(64) NOT NULL,   -- e.g. LOGIN, UPLOAD, DECRYPT, DELETE
    details    TEXT,                   -- JSON payload with context
    ip_address VARCHAR(45),            -- IPv4 or IPv6 (up to 45 chars)
    timestamp  DATETIME    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    status     VARCHAR(16) NOT NULL DEFAULT 'SUCCESS'  -- SUCCESS | FAILURE | PENDING
);
```

| Column       | Type        | Constraints       | Description                             |
|--------------|-------------|-------------------|-----------------------------------------|
| `id`         | INTEGER     | PK, AUTOINCREMENT | Surrogate primary key                   |
| `user_id`    | INTEGER     | FK → users(id)    | Acting user                             |
| `action`     | VARCHAR(64) | NOT NULL          | Canonical action verb (uppercase)       |
| `details`    | TEXT        | NULLABLE          | JSON string with extra context/metadata |
| `ip_address` | VARCHAR(45) | NULLABLE          | Client IP at time of action             |
| `timestamp`  | DATETIME    | NOT NULL, DEFAULT | Event timestamp (UTC)                   |
| `status`     | VARCHAR(16) | NOT NULL          | Outcome: `SUCCESS`, `FAILURE`, `PENDING`|

**Allowed `action` values (non-exhaustive):**

| Action         | Meaning                              |
|----------------|--------------------------------------|
| `LOGIN`        | Successful authentication            |
| `LOGIN_FAIL`   | Failed authentication attempt        |
| `LOGOUT`       | Explicit session termination         |
| `UPLOAD`       | File uploaded and encrypted          |
| `DOWNLOAD`     | Encrypted file decrypted/downloaded  |
| `DELETE_FILE`  | File record and ciphertext removed   |
| `ENCRYPT`      | Standalone encrypt operation         |
| `DECRYPT`      | Standalone decrypt operation         |
| `HASH`         | Hash computation requested           |
| `CHANGE_PASS`  | Password changed                     |

---

### 3.4 `crypto_operations`

Logs individual cryptographic operations (hash, encrypt, decrypt, sign, verify) independently of file management, providing fine-grained audit data for the crypto engine.

```sql
CREATE TABLE crypto_operations (
    id             INTEGER     NOT NULL PRIMARY KEY AUTOINCREMENT,
    user_id        INTEGER     NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    operation_type VARCHAR(32) NOT NULL,   -- HASH | ENCRYPT | DECRYPT | SIGN | VERIFY
    algorithm      VARCHAR(32) NOT NULL,   -- e.g. SHA-256, AES-256-GCM, RSA-OAEP
    input_hash     VARCHAR(255),           -- SHA-256 of input (never the input itself)
    created_at     DATETIME    NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
```

| Column           | Type        | Constraints       | Description                                       |
|------------------|-------------|-------------------|---------------------------------------------------|
| `id`             | INTEGER     | PK, AUTOINCREMENT | Surrogate primary key                             |
| `user_id`        | INTEGER     | FK → users(id)    | User who initiated the operation                  |
| `operation_type` | VARCHAR(32) | NOT NULL          | Type of crypto operation                          |
| `algorithm`      | VARCHAR(32) | NOT NULL          | Algorithm/mode used                               |
| `input_hash`     | VARCHAR(255)| NULLABLE          | SHA-256 fingerprint of the input (not plaintext)  |
| `created_at`     | DATETIME    | NOT NULL, DEFAULT | Operation timestamp (UTC)                         |

---

## 4. Relationships

```
users (1) ────────────────── (N) file_records
  │   ON DELETE CASCADE: deleting a user removes all their file records.
  │   JOIN: file_records.user_id = users.id

users (1) ────────────────── (N) activity_logs
  │   ON DELETE CASCADE: deleting a user removes all their log entries.
  │   JOIN: activity_logs.user_id = users.id

users (1) ────────────────── (N) crypto_operations
      ON DELETE CASCADE: deleting a user removes all their crypto operation logs.
      JOIN: crypto_operations.user_id = users.id
```

> **Design note:** Cascading deletes are intentional for development/testing. In production, consider using soft deletes (`is_active = 0`) on `users` and retaining audit rows for compliance.

---

## 5. SQLAlchemy Model Examples

```python
# models.py
from __future__ import annotations

import datetime
from sqlalchemy import (
    Boolean, DateTime, ForeignKey, Integer, String, Text, func
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class User(Base):
    """Registered SecureVault account."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
    last_login: Mapped[datetime.datetime | None] = mapped_column(DateTime, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    # Relationships
    file_records: Mapped[list[FileRecord]] = relationship(
        "FileRecord", back_populates="owner", cascade="all, delete-orphan"
    )
    activity_logs: Mapped[list[ActivityLog]] = relationship(
        "ActivityLog", back_populates="user", cascade="all, delete-orphan"
    )
    crypto_operations: Mapped[list[CryptoOperation]] = relationship(
        "CryptoOperation", back_populates="user", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<User id={self.id} username={self.username!r}>"


class FileRecord(Base):
    """Metadata for an encrypted file owned by a user."""

    __tablename__ = "file_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    original_name: Mapped[str] = mapped_column(String(255), nullable=False)
    encrypted_path: Mapped[str] = mapped_column(Text, nullable=False)
    algorithm: Mapped[str] = mapped_column(String(32), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    owner: Mapped[User] = relationship("User", back_populates="file_records")

    def __repr__(self) -> str:
        return f"<FileRecord id={self.id} original_name={self.original_name!r}>"


class ActivityLog(Base):
    """Immutable audit trail entry for a user action."""

    __tablename__ = "activity_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    timestamp: Mapped[datetime.datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="SUCCESS"
    )

    user: Mapped[User] = relationship("User", back_populates="activity_logs")

    def __repr__(self) -> str:
        return f"<ActivityLog id={self.id} action={self.action!r} status={self.status!r}>"


class CryptoOperation(Base):
    """Record of a single cryptographic operation performed by a user."""

    __tablename__ = "crypto_operations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    operation_type: Mapped[str] = mapped_column(String(32), nullable=False)
    algorithm: Mapped[str] = mapped_column(String(32), nullable=False)
    input_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    user: Mapped[User] = relationship("User", back_populates="crypto_operations")

    def __repr__(self) -> str:
        return (
            f"<CryptoOperation id={self.id} "
            f"type={self.operation_type!r} algo={self.algorithm!r}>"
        )
```

### Database initialisation

```python
# database.py
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from models import Base

DATABASE_URL = "sqlite:///data/securevault.db"

engine = create_engine(DATABASE_URL, echo=False, future=True)

# Enable WAL mode and foreign-key enforcement on every connection
@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_conn, _connection_record):
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()

SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)

def init_db() -> None:
    Base.metadata.create_all(bind=engine)
```

---

## 6. Indexing Strategy

Indexes are chosen to accelerate the most common query patterns: lookups by user, sorting by time, and filtering by action/status.

```sql
-- users: fast login lookups
CREATE UNIQUE INDEX IF NOT EXISTS idx_users_username  ON users (username);
CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email     ON users (email);

-- file_records: list files for a user (most common query)
CREATE INDEX IF NOT EXISTS idx_file_records_user_id    ON file_records (user_id);
-- filter/sort by creation time within a user's files
CREATE INDEX IF NOT EXISTS idx_file_records_user_time  ON file_records (user_id, created_at DESC);

-- activity_logs: audit queries by user and time range
CREATE INDEX IF NOT EXISTS idx_activity_logs_user_id   ON activity_logs (user_id);
CREATE INDEX IF NOT EXISTS idx_activity_logs_timestamp  ON activity_logs (timestamp DESC);
-- filter by action type (e.g. show only LOGIN_FAIL)
CREATE INDEX IF NOT EXISTS idx_activity_logs_action     ON activity_logs (action);
-- composite: user + time (dashboard view)
CREATE INDEX IF NOT EXISTS idx_activity_logs_user_time  ON activity_logs (user_id, timestamp DESC);

-- crypto_operations: per-user operation history
CREATE INDEX IF NOT EXISTS idx_crypto_ops_user_id       ON crypto_operations (user_id);
CREATE INDEX IF NOT EXISTS idx_crypto_ops_user_time     ON crypto_operations (user_id, created_at DESC);
-- filter by operation type across all users (admin analytics)
CREATE INDEX IF NOT EXISTS idx_crypto_ops_type          ON crypto_operations (operation_type);
```

**SQLAlchemy index declarations (alternative — inline with models):**

```python
from sqlalchemy import Index

# Attach to FileRecord after class body
Index("idx_file_records_user_time", FileRecord.user_id, FileRecord.created_at.desc())

# Attach to ActivityLog
Index("idx_activity_logs_user_time", ActivityLog.user_id, ActivityLog.timestamp.desc())
Index("idx_activity_logs_action",    ActivityLog.action)

# Attach to CryptoOperation
Index("idx_crypto_ops_user_time", CryptoOperation.user_id, CryptoOperation.created_at.desc())
```

---

## 7. Data Migration Notes

SecureVault uses **Alembic** to manage schema changes across versions.

### Initial setup

```bash
# Install Alembic
pip install alembic

# Initialise migration environment (once)
alembic init migrations

# Edit migrations/env.py to import your Base and set target_metadata = Base.metadata
# Then generate the first migration from the current models:
alembic revision --autogenerate -m "initial_schema"
alembic upgrade head
```

### Migration workflow

```
Feature branch ──► edit models.py
                 ──► alembic revision --autogenerate -m "describe_change"
                 ──► review generated script in migrations/versions/
                 ──► alembic upgrade head   (apply)
                 ──► alembic downgrade -1   (rollback if needed)
```

### Key migration guidelines

| Guideline | Detail |
|-----------|--------|
| **Never edit applied migrations** | Create a new revision to fix errors; never modify committed history. |
| **Back up before upgrading** | `cp data/securevault.db data/securevault.db.bak.$(date +%F)` |
| **Test on a copy** | Run `alembic upgrade head` on a copy of the production DB first. |
| **Nullable additions** | Adding a nullable column is non-destructive; SQLite handles it via `ALTER TABLE … ADD COLUMN`. |
| **Column renames/drops** | SQLite does not support `ALTER TABLE … DROP COLUMN` natively in older versions. Use Alembic's batch mode: `with op.batch_alter_table("table") as batch_op: batch_op.drop_column(...)`. |
| **Data backfills** | Add a `data_migration` section to the Alembic script using `op.execute()` for bulk updates. |
| **Argon2 re-hashing** | If Argon2 parameters change (time/memory cost), force re-hash on next login; do not re-hash in bulk offline. |

### Alembic batch mode (SQLite-safe DDL)

```python
# Example: rename a column in SQLite-safe batch mode
def upgrade():
    with op.batch_alter_table("users") as batch_op:
        batch_op.alter_column("username", new_column_name="login_name")

def downgrade():
    with op.batch_alter_table("users") as batch_op:
        batch_op.alter_column("login_name", new_column_name="username")
```

---

## 8. Sample Queries

### 8.1 ORM (SQLAlchemy)

```python
from sqlalchemy.orm import Session
from models import User, FileRecord, ActivityLog, CryptoOperation

# --- User queries ---

# Fetch active user by username
def get_user_by_username(session: Session, username: str) -> User | None:
    return session.query(User).filter(
        User.username == username,
        User.is_active == True
    ).first()

# Fetch user by email
def get_user_by_email(session: Session, email: str) -> User | None:
    return session.query(User).filter(User.email == email).first()

# Update last_login timestamp
def record_login(session: Session, user: User) -> None:
    import datetime
    user.last_login = datetime.datetime.utcnow()
    session.commit()


# --- File record queries ---

# List all files for a user, newest first
def list_user_files(session: Session, user_id: int) -> list[FileRecord]:
    return (
        session.query(FileRecord)
        .filter(FileRecord.user_id == user_id)
        .order_by(FileRecord.created_at.desc())
        .all()
    )

# Total encrypted storage used by a user (bytes)
def total_storage_used(session: Session, user_id: int) -> int:
    from sqlalchemy import func
    result = session.query(func.sum(FileRecord.file_size)).filter(
        FileRecord.user_id == user_id
    ).scalar()
    return result or 0

# Find files encrypted with a specific algorithm
def files_by_algorithm(
    session: Session, user_id: int, algorithm: str
) -> list[FileRecord]:
    return (
        session.query(FileRecord)
        .filter(FileRecord.user_id == user_id, FileRecord.algorithm == algorithm)
        .all()
    )


# --- Activity log queries ---

# Recent N activity entries for a user
def recent_activity(
    session: Session, user_id: int, limit: int = 50
) -> list[ActivityLog]:
    return (
        session.query(ActivityLog)
        .filter(ActivityLog.user_id == user_id)
        .order_by(ActivityLog.timestamp.desc())
        .limit(limit)
        .all()
    )

# Count failed login attempts in the last 15 minutes (brute-force detection)
def recent_login_failures(session: Session, user_id: int) -> int:
    import datetime
    cutoff = datetime.datetime.utcnow() - datetime.timedelta(minutes=15)
    return (
        session.query(ActivityLog)
        .filter(
            ActivityLog.user_id == user_id,
            ActivityLog.action == "LOGIN_FAIL",
            ActivityLog.timestamp >= cutoff,
        )
        .count()
    )

# All FAILURE events across all users (admin view)
def all_failures(session: Session) -> list[ActivityLog]:
    return (
        session.query(ActivityLog)
        .filter(ActivityLog.status == "FAILURE")
        .order_by(ActivityLog.timestamp.desc())
        .all()
    )


# --- Crypto operation queries ---

# Operation breakdown for a user: how many of each type
def operation_summary(session: Session, user_id: int) -> dict[str, int]:
    from sqlalchemy import func
    rows = (
        session.query(CryptoOperation.operation_type, func.count())
        .filter(CryptoOperation.user_id == user_id)
        .group_by(CryptoOperation.operation_type)
        .all()
    )
    return {op_type: count for op_type, count in rows}

# Most-used algorithm across all operations
def most_used_algorithm(session: Session) -> str | None:
    from sqlalchemy import func
    row = (
        session.query(CryptoOperation.algorithm, func.count().label("n"))
        .group_by(CryptoOperation.algorithm)
        .order_by(func.count().desc())
        .first()
    )
    return row.algorithm if row else None
```

### 8.2 Raw SQL

```sql
-- Active users created in the last 30 days
SELECT id, username, email, created_at
FROM users
WHERE is_active = 1
  AND created_at >= datetime('now', '-30 days')
ORDER BY created_at DESC;

-- Total storage used per user (top 10)
SELECT u.username, SUM(f.file_size) AS total_bytes
FROM users u
JOIN file_records f ON f.user_id = u.id
GROUP BY u.id
ORDER BY total_bytes DESC
LIMIT 10;

-- Failed operations in the last 24 hours
SELECT u.username, a.action, a.ip_address, a.timestamp
FROM activity_logs a
JOIN users u ON u.id = a.user_id
WHERE a.status = 'FAILURE'
  AND a.timestamp >= datetime('now', '-1 day')
ORDER BY a.timestamp DESC;

-- Users with more than 5 failed logins in the last hour (potential attack)
SELECT user_id, COUNT(*) AS fail_count
FROM activity_logs
WHERE action = 'LOGIN_FAIL'
  AND timestamp >= datetime('now', '-1 hour')
GROUP BY user_id
HAVING fail_count > 5;

-- Algorithm usage distribution
SELECT algorithm, operation_type, COUNT(*) AS total
FROM crypto_operations
GROUP BY algorithm, operation_type
ORDER BY total DESC;

-- Full activity timeline for a specific user (replace 1 with actual user_id)
SELECT action, details, ip_address, timestamp, status
FROM activity_logs
WHERE user_id = 1
ORDER BY timestamp DESC
LIMIT 100;
```

---

## Appendix: Environment Variables

| Variable       | Default                          | Description                        |
|----------------|----------------------------------|------------------------------------|
| `DATABASE_URL` | `sqlite:///data/securevault.db`  | SQLAlchemy connection string        |
| `DB_ECHO`      | `false`                          | Set `true` to log all SQL to stdout |

> [!TIP]
> To switch to PostgreSQL for production, change `DATABASE_URL` to `postgresql+psycopg2://user:pass@host/dbname` and install `psycopg2-binary`. All models and queries remain unchanged.

> [!CAUTION]
> Never commit `data/securevault.db` to version control. Add it to `.gitignore` immediately. The database file contains password hashes and encrypted file paths.

---

*SecureVault Database Design — maintained by the SecureVault core team.*
