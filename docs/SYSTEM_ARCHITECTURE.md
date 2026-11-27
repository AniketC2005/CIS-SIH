# SecureVault — System Architecture

> **Version:** 1.0  
> **Date:** 2026-11-26  
> **Stack:** Next.js 14 (App Router) · Flask 3 · SQLite + SQLAlchemy · PyCryptodome / cryptography

---

## Table of Contents

1. [High-Level Architecture](#1-high-level-architecture)
2. [Frontend Architecture](#2-frontend-architecture)
3. [Backend Architecture](#3-backend-architecture)
4. [Database Layer](#4-database-layer)
5. [Cryptography Layer](#5-cryptography-layer)
6. [API Communication Flow](#6-api-communication-flow)
7. [Security Boundaries](#7-security-boundaries)
8. [Data Flow Diagrams](#8-data-flow-diagrams)
   - 8a. [Login Flow](#8a-login-flow)
   - 8b. [File Encryption Flow](#8b-file-encryption-flow)
   - 8c. [Hash Comparison Flow](#8c-hash-comparison-flow)
9. [Component Interaction Diagram](#9-component-interaction-diagram)

---

## 1. High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                            CLIENT TIER                                  │
│                                                                         │
│   Browser                                                               │
│   ┌───────────────────────────────────────────────────────────────┐     │
│   │  Next.js 14 — App Router (React Server + Client Components)   │     │
│   │                                                               │     │
│   │  app/                                                         │     │
│   │  ├─ auth/        → Login / Register pages                     │     │
│   │  ├─ dashboard/   → Authenticated home                         │     │
│   │  └─ tools/       → Encrypt, Hash, Compare tools               │     │
│   │                                                               │     │
│   │  components/  hooks/  lib/  types/                            │     │
│   └───────────────────────────────────────────────────────────────┘     │
│                          │  HTTPS / JSON  │  multipart/form-data         │
└──────────────────────────┼───────────────┼─────────────────────────────┘
                           │               │
                           ▼               ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                           SERVER TIER                                   │
│                                                                         │
│   Flask 3  (Python)                                                     │
│   ┌───────────────────────────────────────────────────────────────┐     │
│   │  Blueprints:  auth_bp · files_bp · tools_bp                   │     │
│   │                                                               │     │
│   │  services/   ← business logic                                 │     │
│   │  modules/    ← cryptographic operations (pure Python)         │     │
│   │  models/     ← SQLAlchemy ORM                                 │     │
│   │  routes/     ← HTTP entry points                              │     │
│   └───────────────────────────────────────────────────────────────┘     │
│                          │                                              │
│                          ▼                                              │
│   ┌───────────────────────────────────────────────────────────────┐     │
│   │  DATA TIER                                                    │     │
│   │                                                               │     │
│   │  SQLite database (securevault.db)  ←→  SQLAlchemy ORM        │     │
│   │  backend/storage/  ← encrypted file blobs on disk            │     │
│   └───────────────────────────────────────────────────────────────┘     │
└─────────────────────────────────────────────────────────────────────────┘
```

### Mermaid Overview

```mermaid
flowchart TD
    subgraph Browser["🌐 Browser (Client Tier)"]
        UI["Next.js App Router\nReact Components"]
        HOOKS["Custom Hooks\nuseAuth · useFiles · useTools"]
        APILIB["lib/api.ts\nFetch wrapper + CSRF"]
    end

    subgraph Flask["🐍 Flask Server (Server Tier)"]
        AUTH_BP["Blueprint: auth\n/api/auth/*"]
        FILES_BP["Blueprint: files\n/api/files/*"]
        TOOLS_BP["Blueprint: tools\n/api/tools/*"]
        SVC["Services Layer"]
        CRYPTO["Crypto Modules\n(PyCryptodome / cryptography)"]
        ORM["SQLAlchemy Models"]
    end

    subgraph Data["💾 Data Tier"]
        DB[("SQLite\nsecurevault.db")]
        FS["backend/storage/\nEncrypted Blobs"]
    end

    UI --> HOOKS --> APILIB
    APILIB -- "HTTPS JSON / multipart" --> AUTH_BP
    APILIB -- "HTTPS JSON / multipart" --> FILES_BP
    APILIB -- "HTTPS JSON" --> TOOLS_BP

    AUTH_BP --> SVC --> ORM --> DB
    FILES_BP --> SVC --> CRYPTO
    TOOLS_BP --> CRYPTO
    CRYPTO --> FS
    ORM --> DB
```

---

## 2. Frontend Architecture

### Directory Layout

```
frontend/
├── app/                        ← Next.js App Router root
│   ├── layout.tsx              ← Root layout (providers, fonts, metadata)
│   ├── page.tsx                ← Landing / redirect page
│   ├── auth/
│   │   ├── page.tsx            ← Login + Register (tab-switched)
│   │   └── layout.tsx          ← Unauthenticated shell
│   ├── dashboard/
│   │   ├── page.tsx            ← File vault dashboard
│   │   └── layout.tsx          ← Sidebar + header shell
│   ├── tools/
│   │   └── page.tsx            ← Cryptographic tools panel
│   └── api/                    ← Next.js Route Handlers (thin proxies, optional)
│
├── components/
│   ├── auth/
│   │   ├── LoginForm.tsx
│   │   └── RegisterForm.tsx
│   ├── dashboard/
│   │   ├── FileList.tsx
│   │   ├── FileUploadDropzone.tsx
│   │   └── FileCard.tsx
│   ├── tools/
│   │   ├── EncryptPanel.tsx
│   │   ├── HashPanel.tsx
│   │   └── ComparePanel.tsx
│   ├── layout/
│   │   ├── Sidebar.tsx
│   │   ├── Navbar.tsx
│   │   └── Footer.tsx
│   └── ui/                     ← Shared primitives (Button, Input, Modal, Toast)
│
├── hooks/
│   ├── useAuth.ts              ← Login/logout/session state
│   ├── useFiles.ts             ← Upload, list, download, delete
│   └── useTools.ts             ← Encrypt, hash, compare
│
├── lib/
│   ├── api.ts                  ← Centralised fetch wrapper (base URL, CSRF, error)
│   └── utils.ts                ← Shared helpers (formatBytes, etc.)
│
├── types/
│   └── index.ts                ← Shared TypeScript interfaces (User, File, etc.)
│
└── public/                     ← Static assets
```

### App Router Conventions

| Concept | Implementation |
|---------|---------------|
| Server Components | Default for all `page.tsx` and `layout.tsx` files — zero JS shipped for static shell |
| Client Components | Marked `"use client"` for interactive forms, hooks, and event handlers |
| Route Groups | `(auth)` and `(dashboard)` groups share distinct layouts without URL segments |
| Metadata API | Per-page `export const metadata` for SEO/OG tags |
| Loading UI | `loading.tsx` per route segment for streaming skeleton states |
| Error Boundaries | `error.tsx` per route segment for graceful error display |

### API Layer (`lib/api.ts`)

```
lib/api.ts
  ├─ BASE_URL  = process.env.NEXT_PUBLIC_API_URL  (e.g. http://localhost:5000)
  ├─ apiFetch(path, options)
  │     ├─ Attaches Authorization header (Bearer JWT from session storage)
  │     ├─ Sets Content-Type: application/json (or omits for multipart)
  │     ├─ Throws ApiError on non-2xx
  │     └─ Returns typed JSON response
  └─ Exported helper wrappers:
        authApi  · filesApi  · toolsApi
```

---

## 3. Backend Architecture

### Directory Layout

```
backend/
├── app.py                      ← Flask application factory (create_app)
├── config.py                   ← Configuration classes (Dev / Prod / Test)
├── extensions.py               ← SQLAlchemy, Flask-JWT-Extended, CORS init
│
├── routes/                     ← Blueprint HTTP entry points
│   ├── __init__.py
│   ├── auth.py                 ← /api/auth/register, /login, /logout, /me
│   ├── files.py                ← /api/files/upload, /list, /download/<id>, /delete/<id>
│   └── tools.py                ← /api/tools/encrypt, /decrypt, /hash, /compare
│
├── services/                   ← Business logic (stateless, testable)
│   ├── auth_service.py         ← User creation, credential validation, JWT issuance
│   ├── file_service.py         ← File persistence, retrieval, deletion
│   └── tool_service.py         ← Orchestrates crypto module calls
│
├── modules/                    ← Pure cryptographic operations
│   ├── aes.py                  ← AES-256-GCM encrypt / decrypt
│   ├── hashing.py              ← SHA-256, SHA-512, BLAKE2 digests
│   ├── password.py             ← Argon2id / bcrypt KDF wrappers
│   └── integrity.py            ← HMAC-SHA256 for file integrity tags
│
├── models/                     ← SQLAlchemy ORM models
│   ├── __init__.py
│   ├── user.py                 ← User (id, username, email, password_hash, created_at)
│   └── file.py                 ← VaultFile (id, owner_id, filename, stored_path,
│                                            iv, auth_tag, size, sha256, created_at)
│
└── storage/                    ← Encrypted ciphertext blobs (not served directly)
    └── <uuid>.enc
```

### Flask Blueprint Routing Table

| Blueprint | Prefix | Route | Method | Purpose |
|-----------|--------|-------|--------|---------|
| `auth_bp` | `/api/auth` | `/register` | POST | Create new user |
| `auth_bp` | `/api/auth` | `/login` | POST | Validate credentials, return JWT |
| `auth_bp` | `/api/auth` | `/logout` | POST | Revoke/invalidate token |
| `auth_bp` | `/api/auth` | `/me` | GET | Return current user profile |
| `files_bp` | `/api/files` | `/upload` | POST | Encrypt and store a file |
| `files_bp` | `/api/files` | `/list` | GET | List user's vault files |
| `files_bp` | `/api/files` | `/download/<id>` | GET | Decrypt and stream file |
| `files_bp` | `/api/files` | `/delete/<id>` | DELETE | Remove encrypted blob + DB record |
| `tools_bp` | `/api/tools` | `/encrypt` | POST | Encrypt arbitrary text with AES-GCM |
| `tools_bp` | `/api/tools` | `/decrypt` | POST | Decrypt AES-GCM ciphertext |
| `tools_bp` | `/api/tools` | `/hash` | POST | Hash input string (selectable algo) |
| `tools_bp` | `/api/tools` | `/compare` | POST | Constant-time hash comparison |

### Application Factory (`app.py`)

```python
def create_app(config_name="development"):
    app = Flask(__name__)
    app.config.from_object(config[config_name])

    # Extensions
    db.init_app(app)
    jwt.init_app(app)
    CORS(app, origins=["http://localhost:3000"], supports_credentials=True)

    # Blueprints
    app.register_blueprint(auth_bp,  url_prefix="/api/auth")
    app.register_blueprint(files_bp, url_prefix="/api/files")
    app.register_blueprint(tools_bp, url_prefix="/api/tools")

    return app
```

---

## 4. Database Layer

### Technology

| Component | Choice | Reason |
|-----------|--------|--------|
| Database engine | **SQLite 3** | Zero-config, file-based, adequate for single-instance vault |
| ORM | **SQLAlchemy 2.x** | Declarative models, migrations via Flask-Migrate (Alembic) |
| Migration tool | **Flask-Migrate** | Schema evolution without data loss |

### Entity-Relationship Diagram

```mermaid
erDiagram
    USER {
        int     id           PK
        string  username     UK
        string  email        UK
        string  password_hash
        datetime created_at
    }

    VAULT_FILE {
        int     id           PK
        int     owner_id     FK
        string  original_name
        string  stored_path
        string  iv_b64
        string  auth_tag_b64
        string  sha256_plaintext
        string  hmac_tag
        int     size_bytes
        datetime created_at
    }

    USER ||--o{ VAULT_FILE : "owns"
```

### Model Definitions (abbreviated)

```python
# models/user.py
class User(db.Model):
    __tablename__ = "users"
    id            = db.Column(db.Integer, primary_key=True)
    username      = db.Column(db.String(80),  unique=True, nullable=False)
    email         = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)   # Argon2id output
    created_at    = db.Column(db.DateTime,    default=datetime.utcnow)
    files         = db.relationship("VaultFile", backref="owner", lazy=True)

# models/file.py
class VaultFile(db.Model):
    __tablename__      = "vault_files"
    id                 = db.Column(db.Integer, primary_key=True)
    owner_id           = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    original_name      = db.Column(db.String(255), nullable=False)
    stored_path        = db.Column(db.String(512), nullable=False)   # path inside /storage
    iv_b64             = db.Column(db.String(32),  nullable=False)   # 12-byte IV, base64
    auth_tag_b64       = db.Column(db.String(32),  nullable=False)   # 16-byte GCM tag, base64
    sha256_plaintext   = db.Column(db.String(64),  nullable=False)   # pre-encryption digest
    hmac_tag           = db.Column(db.String(64),  nullable=False)   # ciphertext HMAC
    size_bytes         = db.Column(db.Integer,     nullable=False)
    created_at         = db.Column(db.DateTime,    default=datetime.utcnow)
```

### Storage Conventions

- Database file: `backend/securevault.db`  
- Encrypted blobs: `backend/storage/<uuid4>.enc`  
- The `stored_path` column holds the relative path from the backend root.  
- Raw plaintext is **never** persisted anywhere on disk; only the AES-GCM ciphertext blob is written.

---

## 5. Cryptography Layer

> [!IMPORTANT]
> **All cryptographic operations run exclusively on the backend (Python).** The browser never performs or receives raw keys, passwords, or plaintext secret data. See [§7 Security Boundaries](#7-security-boundaries) for the full policy.

### Library Mapping

| Operation | Library | Function/Class | Mode / Parameters |
|-----------|---------|----------------|-------------------|
| **Symmetric encryption** | `pycryptodome` (`Crypto`) | `Crypto.Cipher.AES` | AES-256-GCM, 12-byte random IV, 16-byte auth tag |
| **Key derivation (passwords)** | `argon2-cffi` | `argon2.PasswordHasher` | Argon2id, time=3, memory=65536 KiB, parallelism=4 |
| **Password hashing (storage)** | `argon2-cffi` | `PasswordHasher.hash()` | PHC string stored in `users.password_hash` |
| **General hashing** | `hashlib` (stdlib) | `hashlib.sha256 / sha512 / blake2b` | Arbitrary-length input → hex digest |
| **HMAC integrity** | `hmac` (stdlib) | `hmac.new(key, msg, hashlib.sha256)` | Protects stored ciphertext from tampering |
| **Secure comparison** | `hmac` (stdlib) | `hmac.compare_digest(a, b)` | Constant-time equality — prevents timing attacks |
| **Secure random** | `secrets` (stdlib) | `secrets.token_bytes(12)` | Cryptographically secure IV / salt generation |
| **JWT signing** | `flask-jwt-extended` | RS256 or HS256 | Access token (15 min) + Refresh token (7 days) |
| **Base64 encoding** | `base64` (stdlib) | `base64.b64encode / b64decode` | Transport encoding for IV, auth tag in JSON |

### Module Responsibilities (`backend/modules/`)

```
modules/
├── aes.py
│   ├─ encrypt_bytes(plaintext: bytes, key: bytes) → (ciphertext, iv, auth_tag)
│   └─ decrypt_bytes(ciphertext: bytes, key: bytes, iv: bytes, auth_tag: bytes) → plaintext
│
├── hashing.py
│   ├─ hash_string(data: str, algorithm: str) → str  (hex digest)
│   └─ SUPPORTED_ALGOS = ["sha256", "sha512", "blake2b"]
│
├── password.py
│   ├─ hash_password(raw: str) → str          (Argon2id PHC string)
│   └─ verify_password(raw: str, hashed: str) → bool
│
└── integrity.py
    ├─ sign_ciphertext(ciphertext: bytes, key: bytes) → str  (hex HMAC)
    └─ verify_ciphertext(ciphertext: bytes, key: bytes, expected: str) → bool
```

### Key Management

```
Per-user encryption key derivation:
  master_key = Argon2id(user_password, salt=user_id_salt, output=32 bytes)

The master_key is derived **on each request** from the submitted password
and is never stored anywhere. It lives only in process memory for the
duration of the encrypt/decrypt operation.
```

---

## 6. API Communication Flow

### Transport

```
Next.js (port 3000)  ──HTTPS──►  Flask (port 5000)
                     ◄──JSON──
```

- CORS allows only `http://localhost:3000` (dev) / the production origin.
- JWT is sent in the `Authorization: Bearer <token>` header (not cookies) to avoid CSRF.
- File uploads use `multipart/form-data`; all other requests use `application/json`.

### Request Lifecycle

```
Browser Component
      │
      │  calls hook method (e.g. useFiles.upload(file))
      ▼
Custom Hook  (hooks/useFiles.ts)
      │
      │  calls lib/api.ts → apiFetch("/api/files/upload", { method: "POST", body: formData })
      ▼
lib/api.ts
      │  attaches Authorization header
      │  sends multipart POST to http://localhost:5000/api/files/upload
      ▼
Flask Route  (routes/files.py → files_bp)
      │  @jwt_required()  — validates Bearer token
      │  validates request schema
      ▼
Service Layer  (services/file_service.py)
      │  reads file bytes
      │  derives encryption key
      ▼
Crypto Module  (modules/aes.py)
      │  AES-256-GCM encrypt
      │  returns (ciphertext, iv, auth_tag)
      ▼
Service Layer
      │  writes ciphertext blob to storage/
      │  persists VaultFile record via SQLAlchemy
      ▼
Flask Route
      │  returns JSON { "id": ..., "name": ..., "size": ... }
      ▼
lib/api.ts  (resolves promise)
      ▼
Custom Hook  (updates React state)
      ▼
Browser Component  (re-renders with new file in list)
```

---

## 7. Security Boundaries

```
┌─────────────────────────────────────────────────┐
│          BROWSER  (untrusted zone)               │
│                                                  │
│  ✅ Renders UI                                   │
│  ✅ Submits credentials / files over HTTPS       │
│  ✅ Displays results returned by backend         │
│                                                  │
│  ❌ NEVER performs encryption or decryption      │
│  ❌ NEVER receives or stores raw keys            │
│  ❌ NEVER receives plaintext file content        │
│     (download streams straight to disk via       │
│      Content-Disposition: attachment)            │
│  ❌ NEVER implements hashing for auth            │
└──────────────────┬──────────────────────────────┘
                   │  HTTPS + JWT
┌──────────────────▼──────────────────────────────┐
│          FLASK BACKEND  (trusted zone)           │
│                                                  │
│  ✅ All Argon2id password hashing                │
│  ✅ All AES-256-GCM encryption/decryption        │
│  ✅ All SHA-256/512 / BLAKE2 hashing             │
│  ✅ HMAC-SHA256 ciphertext integrity             │
│  ✅ Constant-time comparison (hmac.compare_digest)│
│  ✅ JWT minting and validation                   │
│  ✅ Per-user key derivation (Argon2id KDF)       │
│  ✅ Secure random IV generation (secrets module) │
│                                                  │
│  RULE: Plaintext touches only RAM, never disk.   │
│  RULE: Encryption key lives only for one request.│
└──────────────────┬──────────────────────────────┘
                   │  SQLAlchemy
┌──────────────────▼──────────────────────────────┐
│          DATA TIER  (trusted zone)               │
│                                                  │
│  SQLite: hashed passwords, file metadata only    │
│  storage/: AES-GCM ciphertext blobs only         │
│                                                  │
│  ❌ No plaintext passwords                       │
│  ❌ No plaintext file content                    │
│  ❌ No encryption keys                           │
└─────────────────────────────────────────────────┘
```

### Additional Controls

| Control | Mechanism |
|---------|-----------|
| Authentication | JWT (Bearer), short-lived access tokens (15 min) |
| Transport encryption | HTTPS (TLS 1.2+) |
| Input validation | Backend schema validation on every route |
| File access control | `owner_id` check before every file operation |
| Timing-safe comparison | `hmac.compare_digest` for all hash/token comparisons |
| Dependency pinning | `requirements.txt` with pinned versions + hash verification |
| Error responses | Never leak internal paths or stack traces to client |

---

## 8. Data Flow Diagrams

### 8a. Login Flow

```mermaid
sequenceDiagram
    actor User
    participant LoginForm as LoginForm.tsx
    participant Hook as useAuth.ts
    participant API as lib/api.ts
    participant Route as Flask /api/auth/login
    participant Service as auth_service.py
    participant PWD as modules/password.py
    participant DB as SQLite users

    User->>LoginForm: enters username + password
    LoginForm->>Hook: login(username, password)
    Hook->>API: POST /api/auth/login {username, password}
    API->>Route: HTTP POST (JSON body)
    Route->>Service: validate_credentials(username, password)
    Service->>DB: SELECT * FROM users WHERE username=?
    DB-->>Service: User row (password_hash)
    Service->>PWD: verify_password(raw_password, password_hash)
    Note over PWD: Argon2id.verify() — constant-time
    PWD-->>Service: True / False
    alt Credentials valid
        Service-->>Route: User object
        Route-->>API: 200 { access_token, refresh_token, user }
        API-->>Hook: resolves with tokens
        Hook->>Hook: store JWT in memory / sessionStorage
        Hook-->>LoginForm: { success: true }
        LoginForm->>User: redirect → /dashboard
    else Invalid credentials
        Service-->>Route: raise AuthenticationError
        Route-->>API: 401 { error: "Invalid credentials" }
        API-->>Hook: throws ApiError
        Hook-->>LoginForm: { success: false, error }
        LoginForm->>User: show error toast
    end
```

---

### 8b. File Encryption Flow

```mermaid
sequenceDiagram
    actor User
    participant Drop as FileUploadDropzone.tsx
    participant Hook as useFiles.ts
    participant API as lib/api.ts
    participant Route as Flask /api/files/upload
    participant Service as file_service.py
    participant AES as modules/aes.py
    participant HMAC as modules/integrity.py
    participant FS as storage/ (disk)
    participant DB as SQLite vault_files

    User->>Drop: drops file
    Drop->>Hook: upload(file, password)
    Hook->>API: POST /api/files/upload  multipart {file, password}
    API->>Route: HTTP POST + Authorization: Bearer JWT
    Route->>Route: @jwt_required() — validate token
    Route->>Service: encrypt_and_store(file_bytes, filename, password, user_id)

    Service->>Service: sha256_plaintext = hashlib.sha256(file_bytes).hexdigest()
    Service->>Service: derive master_key via Argon2id(password, salt=user_id)
    Service->>AES: encrypt_bytes(file_bytes, master_key)
    Note over AES: iv = secrets.token_bytes(12)\ncipher = AES.new(key, AES.MODE_GCM, nonce=iv)\nciphertext, auth_tag = cipher.encrypt_and_digest(plaintext)
    AES-->>Service: (ciphertext, iv, auth_tag)

    Service->>HMAC: sign_ciphertext(ciphertext, master_key)
    Note over HMAC: hmac.new(master_key, ciphertext, sha256).hexdigest()
    HMAC-->>Service: hmac_tag

    Service->>FS: write  storage/<uuid>.enc  ← ciphertext only
    Service->>DB: INSERT vault_files (owner_id, name, path, iv_b64, auth_tag_b64,\n  sha256_plaintext, hmac_tag, size)
    DB-->>Service: file_id
    Service-->>Route: { file_id, filename, size }
    Route-->>API: 201 { id, name, size, created_at }
    API-->>Hook: resolves
    Hook->>Hook: append file to state list
    Hook-->>Drop: success
    Drop->>User: show success toast + updated file list
```

---

### 8c. Hash Comparison Flow

```mermaid
sequenceDiagram
    actor User
    participant Panel as ComparePanel.tsx
    participant Hook as useTools.ts
    participant API as lib/api.ts
    participant Route as Flask /api/tools/compare
    participant Svc as tool_service.py
    participant Hash as modules/hashing.py

    User->>Panel: enters InputA, InputB, selects algorithm
    Panel->>Hook: compare(inputA, inputB, algorithm)
    Hook->>API: POST /api/tools/compare {input_a, input_b, algorithm}
    API->>Route: HTTP POST + Authorization: Bearer JWT

    Route->>Svc: compare_hashes(input_a, input_b, algorithm)
    Svc->>Hash: hash_string(input_a, algorithm)
    Note over Hash: hashlib.<algo>(data.encode()).hexdigest()
    Hash-->>Svc: digest_a (hex str)

    Svc->>Hash: hash_string(input_b, algorithm)
    Hash-->>Svc: digest_b (hex str)

    Svc->>Svc: result = hmac.compare_digest(digest_a, digest_b)
    Note over Svc: Constant-time comparison — no early exit\nprevents timing-based oracle attacks

    Svc-->>Route: { match: bool, hash_a: str, hash_b: str }
    Route-->>API: 200 { match, hash_a, hash_b, algorithm }
    API-->>Hook: resolves with result
    Hook-->>Panel: { match, hash_a, hash_b }
    Panel->>User: display ✅ Match or ❌ No Match\n+ show both digest values
```

---

## 9. Component Interaction Diagram

```mermaid
flowchart TD
    subgraph Pages["Next.js Pages (app/)"]
        AUTH_PAGE["app/auth/page.tsx"]
        DASH_PAGE["app/dashboard/page.tsx"]
        TOOLS_PAGE["app/tools/page.tsx"]
    end

    subgraph AuthComps["components/auth/"]
        LOGIN["LoginForm.tsx"]
        REGISTER["RegisterForm.tsx"]
    end

    subgraph DashComps["components/dashboard/"]
        FLIST["FileList.tsx"]
        FCARD["FileCard.tsx"]
        FDROP["FileUploadDropzone.tsx"]
    end

    subgraph ToolComps["components/tools/"]
        EPANEL["EncryptPanel.tsx"]
        HPANEL["HashPanel.tsx"]
        CPANEL["ComparePanel.tsx"]
    end

    subgraph UIComps["components/ui/"]
        BTN["Button"]
        INP["Input"]
        MOD["Modal"]
        TOAST["Toast"]
    end

    subgraph LayoutComps["components/layout/"]
        NAV["Navbar.tsx"]
        SIDE["Sidebar.tsx"]
        FOOT["Footer.tsx"]
    end

    subgraph Hooks["hooks/"]
        UAUTH["useAuth.ts"]
        UFILES["useFiles.ts"]
        UTOOLS["useTools.ts"]
    end

    subgraph Lib["lib/"]
        APIFETCH["api.ts (apiFetch)"]
        UTILS["utils.ts"]
    end

    subgraph FlaskAPI["Flask REST API"]
        FAUTH["/api/auth/*"]
        FFILES["/api/files/*"]
        FTOOLS["/api/tools/*"]
    end

    %% Page → Layout
    DASH_PAGE --> NAV
    DASH_PAGE --> SIDE

    %% Pages → Components
    AUTH_PAGE --> LOGIN
    AUTH_PAGE --> REGISTER
    DASH_PAGE --> FLIST
    DASH_PAGE --> FDROP
    FLIST --> FCARD
    TOOLS_PAGE --> EPANEL
    TOOLS_PAGE --> HPANEL
    TOOLS_PAGE --> CPANEL

    %% Components → UI Primitives
    LOGIN --> BTN
    LOGIN --> INP
    REGISTER --> BTN
    REGISTER --> INP
    FDROP --> BTN
    FDROP --> TOAST
    FCARD --> MOD
    EPANEL --> BTN
    EPANEL --> INP
    HPANEL --> BTN
    HPANEL --> INP
    CPANEL --> BTN
    CPANEL --> INP

    %% Components → Hooks
    LOGIN --> UAUTH
    REGISTER --> UAUTH
    FDROP --> UFILES
    FLIST --> UFILES
    FCARD --> UFILES
    EPANEL --> UTOOLS
    HPANEL --> UTOOLS
    CPANEL --> UTOOLS

    %% Hooks → API lib
    UAUTH --> APIFETCH
    UFILES --> APIFETCH
    UTOOLS --> APIFETCH
    APIFETCH --> UTILS

    %% API lib → Flask
    APIFETCH --> FAUTH
    APIFETCH --> FFILES
    APIFETCH --> FTOOLS
```

---

## Appendix A: Tech Stack Summary

| Layer | Technology | Version |
|-------|-----------|---------|
| Frontend framework | Next.js (App Router) | 14.x |
| UI library | React | 18.x |
| Language (FE) | TypeScript | 5.x |
| Styling | Tailwind CSS | 3.x |
| Backend framework | Flask | 3.x |
| Language (BE) | Python | 3.11+ |
| ORM | SQLAlchemy | 2.x |
| Database | SQLite | 3.x |
| Migrations | Flask-Migrate (Alembic) | 4.x |
| Auth tokens | Flask-JWT-Extended | 4.x |
| Symmetric crypto | PyCryptodome | 3.x |
| Password KDF | argon2-cffi | 23.x |
| CORS | Flask-CORS | 4.x |

## Appendix B: Environment Variables

| Variable | Side | Purpose |
|----------|------|---------|
| `NEXT_PUBLIC_API_URL` | Frontend | Base URL of Flask API |
| `SECRET_KEY` | Backend | Flask session / JWT signing secret |
| `JWT_SECRET_KEY` | Backend | JWT signing key (HS256) |
| `DATABASE_URL` | Backend | SQLite path (`sqlite:///securevault.db`) |
| `STORAGE_PATH` | Backend | Absolute path to `backend/storage/` |
| `ARGON2_TIME_COST` | Backend | Argon2id time cost (default 3) |
| `ARGON2_MEMORY_COST` | Backend | Argon2id memory in KiB (default 65536) |

---

*Document generated for the SecureVault CIS project. All cryptographic parameters follow NIST SP 800-131A and OWASP Password Storage Cheat Sheet recommendations.*
