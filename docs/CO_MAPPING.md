# Course Outcome (CO) Mapping — SecureVault

> **Project:** SecureVault — A Full-Stack Cryptography & Secure Systems Application  
> **Course:** Cryptography & Information Security (CIS)  
> **Date:** November 2026

---

## Overview

This document maps every major feature of SecureVault to the course outcomes defined for the Cryptography & Information Security curriculum. Each entry describes the outcome, the corresponding project feature, the precise code location, and how the feature is demonstrated during evaluation.

---

## CO Mapping Table

| CO | Outcome | SecureVault Feature | Code Location | Demonstration |
|----|---------|---------------------|---------------|---------------|
| CO1 | Symmetric Encryption (AES-256-GCM) | File/text encryption & decryption | `vault/crypto/aes.py` | Encrypt a secret; show ciphertext + successful decryption |
| CO2 | Hash Functions (MD5, SHA-1, SHA-256, bcrypt, Argon2) | Hash Playground & password hashing | `vault/crypto/hashing.py` | Run all five algorithms and compare digest lengths / timing |
| CO3 | Message Authentication Codes (HMAC-SHA256) | Vault-entry integrity verification | `vault/crypto/hmac_util.py` | Generate HMAC; tamper with data; show verification failure |
| CO4 | Secure Key Management | Key generation, derivation, storage | `vault/crypto/keygen.py` | Generate AES key via `secrets`; derive key from passphrase (PBKDF2) |
| CO5 | Secure Software Design (Full-Stack) | End-to-end SecureVault application | `app.py`, `vault/`, `frontend/` | Live walkthrough of register → login → encrypt → retrieve flow |
| CO6 | Threat Analysis & Countermeasures | Timing-safe comparison, Argon2 vs MD5 | `vault/auth/compare.py`, `vault/crypto/hashing.py` | Demonstrate timing attack risk on `==`; show `hmac.compare_digest` fix |

---

## Detailed Mapping

---

### CO1 — Understand and Apply Symmetric Encryption

**Course Outcome Statement:**  
Students will understand symmetric key cryptography principles and apply the AES-256-GCM authenticated encryption scheme to protect data confidentiality and integrity.

**SecureVault Feature:**  
*AES-256-GCM File and Text Encryption Module*

SecureVault implements AES-256 in Galois/Counter Mode (GCM), which provides both **confidentiality** (via CTR-mode stream cipher) and **integrity/authenticity** (via the GCM authentication tag). Users can encrypt arbitrary plaintext or uploaded files; the resulting ciphertext, 12-byte random nonce, and 16-byte authentication tag are stored together.

**Code Location:**  
[`vault/crypto/aes.py`](file:///Users/aniketchandapure/CIS/SecureVault/vault/crypto/aes.py)

```python
# Key functions in vault/crypto/aes.py
encrypt_aes_gcm(plaintext: bytes, key: bytes) -> dict
    # Returns {"ciphertext": ..., "nonce": ..., "tag": ...}

decrypt_aes_gcm(ciphertext: bytes, key: bytes, nonce: bytes, tag: bytes) -> bytes
    # Raises ValueError on authentication failure
```

**Demonstration Method:**
1. Navigate to the **Encrypt** tab in SecureVault.
2. Enter a secret message and submit — observe the Base64-encoded ciphertext output.
3. Copy the ciphertext; navigate to **Decrypt**; paste and submit — plaintext is recovered.
4. Manually alter one byte of the ciphertext and attempt decryption — GCM tag verification fails and an error is raised, proving integrity protection.
5. Show the 256-bit key (32 bytes) and 96-bit nonce (12 bytes) in the debug panel.

---

### CO2 — Understand Hash Functions and Their Applications

**Course Outcome Statement:**  
Students will understand cryptographic hash functions, their properties (pre-image resistance, collision resistance), and their appropriate applications — contrasting legacy algorithms (MD5, SHA-1) with modern ones (SHA-256, bcrypt, Argon2).

**SecureVault Feature:**  
*Hash Playground & Password Hashing Module*

The Hash Playground lets users compute digests using five algorithms side-by-side:

| Algorithm | Digest Size | Use Case in SecureVault |
|-----------|-------------|------------------------|
| MD5 | 128 bits | Legacy demo — shown as **insecure** |
| SHA-1 | 160 bits | Legacy demo — deprecated for passwords |
| SHA-256 | 256 bits | File integrity checksums |
| bcrypt | 184 bits (60-char hash) | Demonstrated password hashing (older approach) |
| Argon2id | Variable (default 32 bytes) | **Primary password hashing** (memory-hard) |

**Code Location:**  
[`vault/crypto/hashing.py`](file:///Users/aniketchandapure/CIS/SecureVault/vault/crypto/hashing.py)

```python
# Key functions in vault/crypto/hashing.py
compute_md5(data: str) -> str
compute_sha1(data: str) -> str
compute_sha256(data: str) -> str
hash_bcrypt(password: str) -> str
hash_argon2(password: str) -> str
verify_argon2(password: str, stored_hash: str) -> bool
```

**Demonstration Method:**
1. Open the **Hash Playground** in SecureVault.
2. Enter the same string (e.g., `"password123"`) and compute all five digests simultaneously.
3. Observe digest lengths: MD5 (32 hex chars) → SHA-1 (40) → SHA-256 (64) → bcrypt (60-char) → Argon2 (encoded string with salt + params).
4. Re-submit the same input — Argon2 and bcrypt produce a **different output each time** (salt randomization), while MD5/SHA-1/SHA-256 are deterministic.
5. Time each computation — Argon2 intentionally takes ~100 ms vs MD5's microseconds, demonstrating why slow hashes resist brute-force attacks.

---

### CO3 — Apply Message Authentication Codes

**Course Outcome Statement:**  
Students will understand HMAC construction and apply HMAC-SHA256 to verify the integrity and authenticity of stored vault entries, detecting any tampering in transit or at rest.

**SecureVault Feature:**  
*Vault Entry Integrity Verification via HMAC-SHA256*

Every vault entry (encrypted secret + metadata) is tagged with an HMAC-SHA256 computed over the serialized entry using a server-side MAC key. Before any entry is decrypted or served, the HMAC is re-computed and compared in constant time. A mismatch halts the operation immediately.

**Code Location:**  
[`vault/crypto/hmac_util.py`](file:///Users/aniketchandapure/CIS/SecureVault/vault/crypto/hmac_util.py)

```python
# Key functions in vault/crypto/hmac_util.py
generate_hmac(message: bytes, key: bytes) -> str
    # Returns hex-encoded HMAC-SHA256 digest

verify_hmac(message: bytes, key: bytes, expected_mac: str) -> bool
    # Uses hmac.compare_digest() — constant-time comparison
```

**Demonstration Method:**
1. Store a vault entry; inspect the stored record — the `hmac` field is shown alongside ciphertext.
2. Retrieve the entry normally — HMAC verification passes silently.
3. Using the admin debug panel, flip one byte in the stored ciphertext.
4. Attempt to retrieve the tampered entry — verification fails and the application returns `403 Integrity Check Failed`.
5. Display the HMAC-SHA256 construction diagram: `HMAC(K, m) = H((K ⊕ opad) ∥ H((K ⊕ ipad) ∥ m))`.

---

### CO4 — Implement Secure Key Management

**Course Outcome Statement:**  
Students will implement secure key generation and management practices using cryptographically secure random sources, and derive encryption keys from user passphrases using key derivation functions.

**SecureVault Feature:**  
*AES Key Generation, PBKDF2 Key Derivation, and Key Storage*

SecureVault uses Python's `secrets` module (backed by `/dev/urandom` / `CryptGenRandom`) to generate 256-bit AES keys. For passphrase-based encryption, keys are derived using PBKDF2-HMAC-SHA256 with a random salt and 600,000 iterations (NIST SP 800-132 recommendation). Keys are **never stored in plaintext**; only salts and iteration counts are persisted.

**Code Location:**  
[`vault/crypto/keygen.py`](file:///Users/aniketchandapure/CIS/SecureVault/vault/crypto/keygen.py)

```python
# Key functions in vault/crypto/keygen.py
generate_aes_key() -> bytes
    # secrets.token_bytes(32) → 256-bit key

derive_key_from_passphrase(passphrase: str, salt: bytes = None) -> dict
    # PBKDF2-HMAC-SHA256, 600_000 iterations
    # Returns {"key": bytes, "salt": bytes, "iterations": int}
```

**Demonstration Method:**
1. Navigate to **Key Management** in SecureVault.
2. Click **Generate AES-256 Key** — a fresh 32-byte key appears (hex-encoded).
3. Click again — a completely different key is produced, demonstrating entropy-based generation.
4. Enter a passphrase and click **Derive Key** — observe the derived key, salt, and iteration count output.
5. Enter the same passphrase with the stored salt — the same key is reproduced (deterministic derivation).
6. Enter the passphrase with a different salt — a completely different key is produced, demonstrating the role of the salt.
7. Inspect `secrets.token_bytes` vs `random.randbytes` to highlight the CSPRNG distinction.

---

### CO5 — Design and Develop Secure Software Systems

**Course Outcome Statement:**  
Students will design and develop a full-stack secure software system that integrates cryptographic primitives, authentication, authorisation, and secure coding practices into a cohesive, deployable application.

**SecureVault Feature:**  
*End-to-End SecureVault Application (Backend API + Frontend UI)*

SecureVault is a complete secure vault application combining:

| Layer | Technology | Security Measure |
|-------|-----------|-----------------|
| Backend API | Flask / FastAPI | Input validation, JWT auth, rate limiting |
| Cryptographic Engine | Python `cryptography` lib | AES-GCM, HMAC, PBKDF2, Argon2 |
| Authentication | Argon2id password hashing | Memory-hard, salt + pepper |
| Session Management | JWT (HS256 / RS256) | Short-lived tokens, refresh rotation |
| Data Storage | SQLite / PostgreSQL | Encrypted at rest, parameterised queries |
| Frontend | HTML/CSS/JS | CSP headers, no plaintext secrets in DOM |

**Code Location:**  
- Entry point: [`app.py`](file:///Users/aniketchandapure/CIS/SecureVault/app.py)  
- Crypto engine: [`vault/crypto/`](file:///Users/aniketchandapure/CIS/SecureVault/vault/crypto/)  
- Auth module: [`vault/auth/`](file:///Users/aniketchandapure/CIS/SecureVault/vault/auth/)  
- Frontend: [`frontend/`](file:///Users/aniketchandapure/CIS/SecureVault/frontend/)  
- Routes: [`vault/routes/`](file:///Users/aniketchandapure/CIS/SecureVault/vault/routes/)

**Demonstration Method:**
1. **Register:** Create a new user — Argon2 hash is generated, stored; raw password never touches the DB.
2. **Login:** Authenticate — JWT access token + refresh token issued.
3. **Encrypt & Store:** Encrypt a secret with AES-256-GCM; HMAC is generated and stored alongside.
4. **Retrieve & Decrypt:** Authenticated request fetches entry; HMAC verified; plaintext decrypted and displayed.
5. **Logout:** Tokens invalidated; subsequent requests return `401`.
6. **Architecture walkthrough:** Show the system design diagram below.

```mermaid
flowchart TD
    U([User]) -->|HTTPS| FE[Frontend UI]
    FE -->|REST API + JWT| API[Flask API]
    API -->|Argon2 verify| AUTH[Auth Module]
    API -->|AES-GCM encrypt/decrypt| CRYPTO[Crypto Engine]
    API -->|HMAC verify| HMAC[HMAC Util]
    CRYPTO -->|secrets / PBKDF2| KEYS[Key Manager]
    API -->|Parameterised SQL| DB[(Database)]
```

---

### CO6 — Analyze Security Threats and Implement Countermeasures

**Course Outcome Statement:**  
Students will identify common security vulnerabilities (timing attacks, weak hash algorithms, insecure comparisons) and implement appropriate cryptographic and software countermeasures.

**SecureVault Feature:**  
*Timing-Safe Comparison and Algorithm Strength Analysis*

SecureVault explicitly addresses two threat categories:

**Threat 1 — Timing Attacks on String Comparison**  
Naive `==` comparison on HMAC or password digests leaks timing information (exits early on first mismatch), enabling byte-by-byte brute-force. SecureVault uses `hmac.compare_digest()` which always runs in constant time regardless of where the first mismatch occurs.

**Threat 2 — Weak Password Hashing (MD5 / SHA-1)**  
MD5 and SHA-1 are fast, deterministic, and have known collision attacks. Without a salt, they are trivially defeated by rainbow tables. SecureVault defaults to Argon2id — a memory-hard function that resists GPU and ASIC brute-force attacks by design.

**Code Location:**  
- Timing-safe comparison: [`vault/auth/compare.py`](file:///Users/aniketchandapure/CIS/SecureVault/vault/auth/compare.py)  
- Hash algorithm comparison: [`vault/crypto/hashing.py`](file:///Users/aniketchandapure/CIS/SecureVault/vault/crypto/hashing.py)

```python
# vault/auth/compare.py

import hmac

def unsafe_compare(a: str, b: str) -> bool:
    """INSECURE — early exit on first mismatch (timing leak)."""
    return a == b

def safe_compare(a: str, b: str) -> bool:
    """SECURE — constant-time comparison (no timing leak)."""
    return hmac.compare_digest(a.encode(), b.encode())
```

```python
# Threat comparison table (from vault/crypto/hashing.py docstring)
# Algorithm | Salted | Memory-Hard | Collision-Resistant | Recommended
# MD5       |  No    |     No      |        No           |     ✗
# SHA-1     |  No    |     No      |   Weak (SHAttered)  |     ✗
# SHA-256   |  No    |     No      |       Yes           |  ✓ (checksums)
# bcrypt    |  Yes   |     No      |       Yes           |  ✓ (passwords)
# Argon2id  |  Yes   |     Yes     |       Yes           |  ✓✓ (best)
```

**Demonstration Method:**
1. Open the **Security Analysis** tab in SecureVault.
2. **Timing attack demo:** Run the built-in timing benchmark — compare 1,000 iterations of `==` vs `hmac.compare_digest` on deliberately mismatched digests; plot the timing distribution.
3. Observe that `==` shows variable timing (shorter for early mismatches); `compare_digest` shows uniform timing.
4. **Hash strength demo:** Use the Hash Playground to hash the same password with MD5, bcrypt, and Argon2.
5. Run the included offline cracking simulation (`scripts/crack_demo.py`) against an MD5 hash — cracks in < 1 s using a small wordlist.
6. Run the same against an Argon2id hash — infeasible within the demo time window.
7. Discuss the OWASP Password Storage Cheat Sheet recommendations and how SecureVault aligns.

---

## Summary Matrix

| CO | Primary Concept | Algorithm / Tool | Secure Coding Practice |
|----|----------------|-----------------|----------------------|
| CO1 | Symmetric Encryption | AES-256-GCM | Authenticated encryption; random nonce per operation |
| CO2 | Hash Functions | MD5 → SHA-256 → Argon2id | Contrast legacy vs modern; salt randomisation |
| CO3 | Message Authentication | HMAC-SHA256 | Integrity verification before decryption |
| CO4 | Key Management | `secrets.token_bytes`, PBKDF2 | CSPRNG; salt + high iteration count |
| CO5 | Secure System Design | Full-stack SecureVault | Layered security; least privilege; input validation |
| CO6 | Threat Analysis | Timing-safe compare; Argon2 vs MD5 | Defence-in-depth; algorithm deprecation awareness |

---

## References

- NIST SP 800-38D — *Recommendation for Block Cipher Modes of Operation: GCM and GMAC*
- NIST SP 800-132 — *Recommendation for Password-Based Key Derivation*
- RFC 2104 — *HMAC: Keyed-Hashing for Message Authentication*
- RFC 9106 — *Argon2 Memory-Hard Function for Password Hashing and Proof-of-Work*
- OWASP Password Storage Cheat Sheet — <https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html>
- Python `cryptography` library — <https://cryptography.io>
- Python `secrets` module — <https://docs.python.org/3/library/secrets.html>

---

*Generated for SecureVault — CIS Course Outcome Mapping | November 2026*
