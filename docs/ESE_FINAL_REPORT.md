# SecureVault — ESE Final Project Report

## 1. Project Abstract
**SecureVault** is a full-stack cybersecurity and encrypted file storage platform built with **Next.js (TypeScript)** on the frontend and **Python Flask + SQLite (SQLAlchemy ORM)** on the backend. It integrates two core Cryptography and Information Security (CIS) practical assignments—**Message Digest generation (MD5, SHA-1, SHA-256)** and **Message Authentication using HMAC-SHA256**—and extends them with **AES-256-GCM authenticated encryption**, **Argon2id password hashing**, and **envelope key management** so that plaintext encryption keys are never stored in the database.

---

## 2. Problem Statement
Conventional file storage applications often:
1. Store user files in plaintext on disk, exposing confidential data if storage is compromised.
2. Lack cryptographic integrity and metadata authentication, allowing silent tampering of files or database records.
3. Use weak or fast hash functions (such as unsalted MD5 or SHA-1) for password storage, leaving credentials vulnerable to rainbow-table and GPU brute-force attacks.
4. Expose cryptographic primitives in client-side JavaScript rather than enforcing them on a trusted backend.

---

## 3. Objectives
1. Implement **secure user authentication** using Argon2id password hashing, JWT session tokens, and server-side token revocation on logout.
2. Implement **Practical Assignment 1 (Message Digest)** using Python `hashlib` (SHA-256 for primary security checks; MD5 and SHA-1 for educational comparison).
3. Implement **Practical Assignment 2 (HMAC-SHA256)** using Python `hmac` and `hashlib` with `hmac.compare_digest()` to authenticate file metadata and reject tampered records.
4. Implement **AES-256-GCM authenticated encryption** using the Python `cryptography` library with unique 96-bit nonces and envelope key wrapping.
5. Provide a **live ESE Demonstration Interface** displaying original file digests, encrypted ciphertext metadata, HMAC tags, and step-by-step verification results.

---

## 4. System Architecture

```
┌──────────────────────────────────┐       HTTPS / REST (JSON + FormData)       ┌────────────────────────────────────┐
│     Next.js 14 Frontend          │ ─────────────────────────────────────────► │       Python Flask Backend         │
│  React • TypeScript • Tailwind   │                                            │  Auth • Crypto • Files • Dashboard │
│  Framer Motion • Recharts • Zod  │ ◄───────────────────────────────────────── │  hashlib • hmac • cryptography     │
└──────────────────────────────────┘         JWT Bearer + Verification Headers  └─────────────────┬──────────────────┘
                                                                                                  │
                                                                          ┌───────────────────────┴──────────────────────┐
                                                                          ▼                                              ▼
                                                            ┌──────────────────────────┐                   ┌──────────────────────────┐
                                                            │   SQLite (SQLAlchemy)    │                   │  Dedicated Vault Storage │
                                                            │ users, file_records,     │                   │  storage/encrypted/*.enc │
                                                            │ activity_logs,           │                   │  (AES-256-GCM ciphertext │
                                                            │ revoked_tokens           │                   │   + 128-bit GCM auth tag)│
                                                            └──────────────────────────┘                   └──────────────────────────┘
```

- **Strict Security Boundary:** Zero cryptographic algorithms run in frontend JavaScript. All hashing, HMAC signing, key generation, encryption, and decryption execute exclusively in Python on the Flask backend.
- **Key Separation:** `VAULT_ENCRYPTION_MASTER_KEY` (key wrapping) and `VAULT_HMAC_SECRET_KEY` (metadata HMAC) are strictly separated and loaded from `.env` environment variables.

---

## 5. Data Flow Diagram (DFD)

### Level-1 DFD: Secure Upload & Authorized Download

```
[User] ──(1. File)──► [Upload Controller] ──► [hashlib: SHA-256, MD5, SHA-1]
                                                    │
                                                    ▼
[SQLite DB] ◄──(5. Metadata + Wrapped DEK + HMAC)── [AES-256-GCM + Envelope Wrap + HMAC-SHA256]
                                                    │
                                                    ▼
                                            [storage/encrypted/*.enc]

Download / Verify Flow:
[User] ──► [Verify Ownership] ──► [Verify HMAC-SHA256 (compare_digest)] ──► [Unwrap DEK]
                                                                                │
                                                                                ▼
[User] ◄──(Original File)── [Compare SHA-256] ◄── [AES-256-GCM Decrypt & Verify 128-bit Tag]
```

---

## 6. Use Case Diagram

```
                  +-------------------------------------------+
                  |               SecureVault                 |
                  |                                           |
  (Registered)    |  (o) Register / Login (Argon2id + JWT)    |
     User   ------+  (o) Upload & Encrypt File (AES-256-GCM)  |
                  |  (o) Verify Integrity (HMAC + GCM + SHA)  |
                  |  (o) Decrypt & Download Original File     |
                  |  (o) Compute Message Digest (MD5/SHA1/256)|
                  |  (o) Generate & Verify HMAC-SHA256        |
                  |  (o) Generate CSPRNG Keys (secrets)       |
                  |  (o) View Security Dashboard & Audit Logs |
                  +-------------------------------------------+
```

---

## 7. Algorithm Explanations
1. **SHA-256 / SHA-1 / MD5 (`hashlib`)**:
   - Deterministic one-way compression functions producing fixed-length digests (256-bit, 160-bit, 128-bit).
   - **SHA-256** is collision-resistant and used for real file integrity verification; **MD5** and **SHA-1** are included for educational comparison because practical collision attacks exist against them.
2. **HMAC-SHA256 (`hmac` + `hashlib`)**:
   - Computes `H((K' ⊕ opad) || H((K' ⊕ ipad) || m))` using a secret 256-bit key `K`.
   - Protects both integrity and authenticity of canonical file metadata (`user_id`, `original_filename`, `stored_filename`, `file_size`, `sha256_hash`, `nonce_b64`, `created_at`). Verified in constant time via `hmac.compare_digest()`.
3. **AES-256-GCM (`cryptography.hazmat.primitives.ciphers.aead.AESGCM`)**:
   - Authenticated Encryption with Associated Data (AEAD). Uses a unique per-file 256-bit key (DEK) and 96-bit random nonce (`secrets.token_bytes(12)`), producing ciphertext plus a 128-bit GHASH authentication tag.
   - The per-file DEK is wrapped with `VAULT_ENCRYPTION_MASTER_KEY` before database storage.
4. **Argon2id (`argon2-cffi`)**:
   - Memory-hard password hashing (`memory_cost=65536` KiB, `time_cost=3`, `parallelism=2`) resistant to GPU/ASIC brute-force attacks.

---

## 8. Module Descriptions
| Module | Responsibility |
|---|---|
| `backend/app.py` | Flask application factory, CORS setup, blueprint registration, SQLite init, sanitized error handlers |
| `backend/config.py` | Environment-driven configuration; loads separated secret keys from `.env` |
| `backend/services/crypto_service.py` | All cryptographic primitives (`hashlib`, `hmac`, `AESGCM`, `secrets`, `argon2-cffi`) |
| `backend/services/auth_service.py` | Registration, login, JWT issuance, logout token revocation, activity logging |
| `backend/services/file_service.py` | File validation, path-traversal guard, encrypt/HMAC upload, verify/decrypt download |
| `backend/routes/*.py` | REST blueprints (`/api/auth`, `/api/crypto`, `/api/files`, `/api/dashboard`) |
| `backend/models/*.py` | SQLAlchemy models (`User`, `FileRecord`, `ActivityLog`, `CryptoOperation`, `RevokedToken`) |
| `frontend/app/tools/vault/page.tsx` | Secure File Vault & Live ESE Cryptographic Demonstration Interface |
| `frontend/app/tools/hash/page.tsx` | Practical 1: Message Digest & timing-safe comparison UI |
| `frontend/app/tools/hmac/page.tsx` | Practical 2: HMAC-SHA256 generation & verification UI |

---

## 9. Test Cases and Results

| Test ID | Scenario | Expected Result | Observed Result |
|---|---|---|---|
| **TC-1** | Successful Verification (`.txt`, `.json`, `.png`) | Upload hashes, encrypts, signs HMAC; verify & download succeed | **PASSED** |
| **TC-2** | File Tampering (ciphertext byte flipped on disk) | AES-256-GCM tag verification fails (`403`); download rejected | **PASSED** |
| **TC-3** | Unauthorized Access (User B requests User A's file) | Cross-user verify/download/delete rejected (`403`); logout revokes JWT (`401`) | **PASSED** |
| **TC-4** | Incorrect HMAC Authentication (wrong key / modified metadata) | `hmac.compare_digest()` returns `False`; download rejected (`403`) | **PASSED** |
| **TC-5** | Password Security & Path Traversal | Passwords stored as `$argon2id$...` hashes; `../../evil.sh` rejected (`400`) | **PASSED** |

---

## 10. Conclusion and Future Scope
**Conclusion:** SecureVault demonstrates how classical CIS primitives (message digests and HMAC-SHA256) combine with modern AEAD encryption (AES-256-GCM) and memory-hard password hashing (Argon2id) to deliver end-to-end confidentiality, integrity, and authenticity.

**Future Scope:**
- Asymmetric key exchange (RSA/ECDH) for encrypted multi-user file sharing.
- Hardware Security Module (HSM) or cloud KMS integration for Master KEK rotation.
- Streaming chunked AES-GCM encryption for multi-gigabyte files.
