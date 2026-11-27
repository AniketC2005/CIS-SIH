# 🔐 SecureVault

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-14+-000000?style=for-the-badge&logo=next.js&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.x-000000?style=for-the-badge&logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-3-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

> **SecureVault** is a full-stack cybersecurity SaaS application that provides enterprise-grade cryptographic tools through a clean, modern web interface. From password hashing with Argon2/bcrypt to AES-256-GCM file encryption, SecureVault puts powerful security primitives at your fingertips — all backed by a Python/Flask REST API and surfaced through a responsive Next.js dashboard.

---

## ✨ Features

- 🔑 **Password Hashing** — Hash passwords using industry-standard algorithms: Argon2id, bcrypt, SHA-256, SHA-1, and MD5. Verify existing hashes against plaintext inputs.
- 📁 **File Encryption & Decryption** — Encrypt and decrypt files with AES-256-GCM, ensuring both confidentiality and authenticity via authenticated encryption.
- 🔍 **Hash Comparison** — Compute and compare cryptographic hashes (MD5, SHA-1, SHA-256) side-by-side for integrity verification.
- ✅ **HMAC Verification** — Generate and verify HMAC-SHA256 message authentication codes to prove data integrity and authenticity.
- 🎲 **Secure Key Generation** — Generate cryptographically secure random keys, tokens, and passwords of arbitrary length using Python's `secrets` module.
- 📊 **Dashboard Analytics** — Visualise operation history, algorithm usage frequency, and security activity trends via interactive Recharts graphs.
- 🛡️ **Audit Logging** — Every cryptographic operation is logged in SQLite with timestamps for traceability and compliance.
- 🌐 **REST API** — All features are exposed as a clean JSON REST API, making SecureVault easy to integrate into CI/CD pipelines or other services.

---

## 🧰 Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| **Frontend** | [Next.js 14](https://nextjs.org/) + React | App framework & SSR |
| **Frontend** | TypeScript | Type-safe UI development |
| **Frontend** | Tailwind CSS | Utility-first styling |
| **Frontend** | Framer Motion | Animations & transitions |
| **Frontend** | Lucide React | Icon library |
| **Frontend** | Recharts | Dashboard data visualisation |
| **Frontend** | React Hook Form + Zod | Form management & validation |
| **Backend** | Python 3.10+ | Server runtime |
| **Backend** | Flask | REST API framework |
| **Backend** | SQLAlchemy ORM | Database abstraction layer |
| **Database** | SQLite | Lightweight embedded database |
| **Cryptography** | `hashlib` | MD5, SHA-1, SHA-256 hashing |
| **Cryptography** | `hmac` | HMAC-SHA256 message authentication |
| **Cryptography** | `cryptography` (PyCA) | AES-256-GCM encryption |
| **Cryptography** | `secrets` | Cryptographically secure RNG |
| **Cryptography** | `argon2-cffi` / `bcrypt` | Password hashing & verification |

---

## 🚀 Quick Start

### Prerequisites

- **Python** 3.10 or higher
- **Node.js** 18 or higher & npm

### 1️⃣ Clone the Repository

```bash
git clone https://github.com/your-org/SecureVault.git
cd SecureVault
```

### 2️⃣ Run the Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

The Flask API server will start at **http://localhost:5000**.

### 3️⃣ Run the Frontend

Open a **new terminal** tab, then:

```bash
cd frontend
npm install
npm run dev
```

The Next.js development server will start at **http://localhost:3000**.

> [!TIP]
> Both services must run simultaneously. The frontend proxies API requests to `http://localhost:5000` via the Next.js API route configuration.

---

## 🏗️ Architecture Overview

```
┌───────────────────────────────────────────────────────────────┐
│                        Browser / Client                        │
│              Next.js 14  ·  React  ·  TypeScript              │
│          Tailwind CSS  ·  Framer Motion  ·  Recharts           │
└──────────────────────────┬────────────────────────────────────┘
                           │  HTTP / JSON (REST)
                           ▼
┌───────────────────────────────────────────────────────────────┐
│                      Flask REST API                            │
│          Python 3.10+  ·  Flask  ·  SQLAlchemy ORM            │
│    hashlib · hmac · cryptography · secrets · argon2 · bcrypt   │
└──────────────────────────┬────────────────────────────────────┘
                           │  SQLAlchemy
                           ▼
┌───────────────────────────────────────────────────────────────┐
│                    SQLite Database                              │
│              operation_logs  ·  users  ·  keys                 │
└───────────────────────────────────────────────────────────────┘
```

**Data flow:**

1. The user interacts with the **Next.js** frontend (forms, file uploads, dashboard).
2. The frontend sends authenticated **REST API** requests to the Flask backend.
3. Flask executes the requested **cryptographic operation** using Python libraries.
4. Results and audit records are persisted to **SQLite** via SQLAlchemy.
5. The JSON response is returned and rendered in the UI (including analytics fed to Recharts).

---

## 📂 Folder Structure

```
SecureVault/
├── backend/                        # Python / Flask API
│   ├── app.py                      # Application entry point
│   ├── requirements.txt            # Python dependencies
│   ├── config.py                   # Environment & app configuration
│   ├── models/
│   │   ├── __init__.py
│   │   ├── operation_log.py        # SQLAlchemy model: audit log
│   │   └── key_store.py            # SQLAlchemy model: key storage
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── hashing.py              # /api/hash/* endpoints
│   │   ├── encryption.py           # /api/encrypt/* endpoints
│   │   ├── hmac_routes.py          # /api/hmac/* endpoints
│   │   ├── keygen.py               # /api/keygen/* endpoints
│   │   └── analytics.py            # /api/analytics/* endpoints
│   ├── services/
│   │   ├── hash_service.py         # Hashing business logic
│   │   ├── encryption_service.py   # AES-256-GCM logic
│   │   ├── hmac_service.py         # HMAC logic
│   │   └── keygen_service.py       # Key generation logic
│   └── database.db                 # SQLite database (auto-created)
│
├── frontend/                       # Next.js / React application
│   ├── package.json
│   ├── tsconfig.json
│   ├── tailwind.config.ts
│   ├── next.config.ts
│   ├── public/
│   │   └── logo.svg
│   └── src/
│       ├── app/                    # Next.js App Router pages
│       │   ├── layout.tsx
│       │   ├── page.tsx            # Landing / home page
│       │   ├── dashboard/
│       │   ├── hash/
│       │   ├── encrypt/
│       │   ├── hmac/
│       │   └── keygen/
│       ├── components/             # Reusable UI components
│       │   ├── Navbar.tsx
│       │   ├── Sidebar.tsx
│       │   ├── Dashboard/
│       │   └── forms/
│       ├── lib/
│       │   ├── api.ts              # Axios / fetch API client
│       │   └── utils.ts
│       └── types/
│           └── index.ts            # Shared TypeScript types
│
└── README.md
```

---

## 📡 API Endpoints Reference

### 🔑 Hashing  `/api/hash`

| Method | Endpoint | Description | Request Body |
|--------|----------|-------------|--------------|
| `POST` | `/api/hash/compute` | Hash a plaintext string | `{ "text": "...", "algorithm": "sha256 \| sha1 \| md5 \| argon2 \| bcrypt" }` |
| `POST` | `/api/hash/verify` | Verify plaintext against a hash | `{ "text": "...", "hash": "...", "algorithm": "..." }` |
| `POST` | `/api/hash/compare` | Compare two hash values | `{ "hash1": "...", "hash2": "..." }` |

### 📁 Encryption  `/api/encrypt`

| Method | Endpoint | Description | Request Body |
|--------|----------|-------------|--------------|
| `POST` | `/api/encrypt/file` | Encrypt a file (AES-256-GCM) | `multipart/form-data: file, key (optional)` |
| `POST` | `/api/encrypt/decrypt` | Decrypt an encrypted file | `multipart/form-data: file, key, nonce, tag` |
| `POST` | `/api/encrypt/text` | Encrypt a plaintext string | `{ "text": "...", "key": "..." }` |

### ✅ HMAC  `/api/hmac`

| Method | Endpoint | Description | Request Body |
|--------|----------|-------------|--------------|
| `POST` | `/api/hmac/generate` | Generate an HMAC-SHA256 tag | `{ "message": "...", "key": "..." }` |
| `POST` | `/api/hmac/verify` | Verify an HMAC tag | `{ "message": "...", "key": "...", "tag": "..." }` |

### 🎲 Key Generation  `/api/keygen`

| Method | Endpoint | Description | Request Body |
|--------|----------|-------------|--------------|
| `POST` | `/api/keygen/key` | Generate a secure random key | `{ "length": 32, "format": "hex \| base64 \| bytes" }` |
| `POST` | `/api/keygen/password` | Generate a secure password | `{ "length": 20, "charset": "full \| alphanumeric \| numeric" }` |
| `POST` | `/api/keygen/token` | Generate a URL-safe token | `{ "length": 32 }` |

### 📊 Analytics  `/api/analytics`

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/analytics/summary` | Total operation counts by type |
| `GET` | `/api/analytics/history` | Paginated operation log |
| `GET` | `/api/analytics/algorithms` | Algorithm usage frequency |

---

## 🛡️ Security Notes

> [!IMPORTANT]
> SecureVault is designed as an educational and internal-tooling platform. Review all security notes before deploying to production.

- **Argon2id is the recommended algorithm** for password hashing. MD5 and SHA-1 are included for legacy compatibility and educational purposes only — do **not** use them for new password storage.
- **AES-256-GCM** provides authenticated encryption: it guarantees both confidentiality (cipher) and integrity (authentication tag). Never reuse a nonce with the same key.
- **Keys are never stored in plaintext.** Generated keys are returned once and are the user's responsibility to store securely (e.g., in a secrets manager).
- **HMAC comparisons** use `hmac.compare_digest` to prevent timing-attack leakage.
- **SQLite** is suitable for single-server deployments and development. For production scale, migrate to PostgreSQL via the SQLAlchemy connection string in `config.py`.
- **HTTPS** must be enforced in production. Run the Flask app behind a reverse proxy (e.g., Nginx or Caddy) with TLS termination.
- **Environment variables** — Never commit secret keys or credentials. Use a `.env` file (excluded via `.gitignore`) and load them with `python-dotenv`.
- **Rate limiting** — Add Flask-Limiter to production deployments to guard sensitive endpoints against brute-force attacks.
- **CORS** — The backend is configured to accept requests from `localhost:3000` only. Update `CORS_ORIGINS` in `config.py` before deploying.

---

## 📄 License

```
MIT License

Copyright (c) 2026 SecureVault Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.
```

---

<p align="center">
  Built with ❤️ and 🔐 by the SecureVault Team
</p>
