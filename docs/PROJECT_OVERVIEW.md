# SecureVault — Project Overview

> **Version:** 1.0.0 · **Last Updated:** November 26, 2026 · **Classification:** Internal / Public Documentation

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Problem Statement](#2-problem-statement)
3. [Solution](#3-solution)
4. [Key Features](#4-key-features)
   - 4.1 [Password Hashing](#41-password-hashing)
   - 4.2 [File Encryption & Decryption](#42-file-encryption--decryption)
   - 4.3 [Hash Comparison](#43-hash-comparison)
   - 4.4 [HMAC Verification](#44-hmac-verification)
   - 4.5 [Secure Key Generation](#45-secure-key-generation)
   - 4.6 [Security Dashboard](#46-security-dashboard)
5. [Target Users](#5-target-users)
6. [Project Scope & Limitations](#6-project-scope--limitations)
7. [Future Enhancements](#7-future-enhancements)

---

## 1. Executive Summary

**SecureVault** is a cloud-native cybersecurity SaaS platform that places enterprise-grade cryptographic tooling directly in the hands of developers, security engineers, and organizations — without requiring deep expertise in cryptography internals.

In an era where data breaches, credential stuffing attacks, and ransomware incidents make global headlines daily, most development teams still implement security features ad hoc, relying on deprecated algorithms or misconfigured libraries. SecureVault bridges this gap by offering a unified, opinionated, and auditable cryptographic service layer that is correct by default.

Built on modern cryptographic standards — including **Argon2**, **AES-256-GCM**, **HMAC-SHA256**, and timing-safe primitives — SecureVault abstracts away the complexity of low-level cryptography while exposing a clean API, an interactive web dashboard, and comprehensive audit logging. Teams can integrate SecureVault's capabilities in minutes, not months, and security officers gain full visibility through a real-time Security Dashboard.

SecureVault is designed to be:
- **Correct** — follows NIST, OWASP, and RFC-compliant implementations
- **Transparent** — every cryptographic operation is logged and auditable
- **Accessible** — usable by developers regardless of cryptography background
- **Extensible** — modular architecture supporting future algorithm additions

---

## 2. Problem Statement

### Why Secure Cryptography Matters

Cryptography is the foundational layer of digital security. When it is implemented incorrectly — or not at all — the consequences cascade across entire systems, exposing users, organizations, and infrastructure to irreversible harm.

### The Scale of the Problem

| Threat Category | Real-World Impact |
|---|---|
| Weak password storage | 81% of data breaches involve stolen or weak credentials *(Verizon DBIR)* |
| Unencrypted sensitive files | Regulatory fines under GDPR, HIPAA, PCI-DSS can reach millions |
| Timing-vulnerable comparisons | Allows attackers to infer secret values byte-by-byte |
| Missing HMAC verification | Enables message forgery and data tampering in transit |
| Insecure random key generation | Predictable keys compromise all downstream encryption |

### Common Developer Pitfalls

Despite awareness campaigns, dangerous patterns remain widespread in production systems:

- **MD5 and SHA-1 for password storage** — these are fast hashing algorithms designed for data integrity, not password security. They can be brute-forced at billions of guesses per second using commodity hardware and GPU clusters. Rainbow tables make pre-computed attacks even faster.
- **ECB mode or unauthenticated AES** — encrypting files without authentication (e.g., AES-CBC without a MAC) allows attackers to tamper with ciphertext without detection. Bit-flipping attacks can alter plaintext in predictable ways.
- **`==` for hash or token comparison** — Python's native string equality short-circuits on the first mismatched byte, leaking timing information that sophisticated adversaries can exploit to reconstruct secrets.
- **`random` module for security tokens** — Python's `random` is a Mersenne Twister PRNG seeded from system time. Its output is predictable and completely unsuitable for cryptographic keys, tokens, or nonces.
- **Absent integrity verification** — APIs and file pipelines that accept data without an HMAC or digital signature are vulnerable to man-in-the-middle and supply chain injection attacks.

### The Gap SecureVault Fills

Most teams lack:
1. The cryptography expertise to implement these primitives correctly from scratch
2. The tooling to audit which algorithms are in use and whether they remain compliant
3. A unified interface that covers the full cryptographic surface area of a modern application

---

## 3. Solution

### SecureVault's Approach

SecureVault is a **modular cryptographic services platform** delivered as a SaaS application. Rather than reinventing every wheel, it wraps best-in-class, battle-tested cryptographic libraries (Python `cryptography`, `argon2-cffi`, `bcrypt`, `hashlib`, `hmac`, `secrets`) in an opinionated, secure-by-default service layer.

### Core Design Principles

| Principle | Implementation |
|---|---|
| **Secure defaults** | Strongest available algorithm is pre-selected; weaker options require explicit opt-in with visible warnings |
| **No silent failures** | Invalid operations return structured errors, never silently degrade |
| **Auditability** | Every cryptographic action is timestamped and written to an immutable activity log |
| **Separation of concerns** | Hashing, encryption, verification, and key management are independent modules |
| **Zero credential storage** | SecureVault never persists plaintext passwords, keys, or unencrypted file contents |

### Architecture at a Glance

```
┌─────────────────────────────────────────────────────────┐
│                     Web Interface                        │
│         (Flask + Jinja2 + Bootstrap + Chart.js)          │
└──────────────────────┬──────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────┐
│                   Flask Backend                          │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐   │
│  │ Password │ │   File   │ │  Hash    │ │  HMAC    │   │
│  │ Hashing  │ │  Crypto  │ │ Compare  │ │  Verify  │   │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘   │
│  ┌──────────┐ ┌──────────────────────────────────────┐  │
│  │  Key Gen │ │          Audit & Analytics           │  │
│  └──────────┘ └──────────────────────────────────────┘  │
└──────────────────────┬──────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────┐
│              Cryptographic Engine Layer                  │
│    argon2-cffi · bcrypt · hashlib · cryptography        │
│              hmac · secrets · os.urandom                 │
└─────────────────────────────────────────────────────────┘
```

---

## 4. Key Features

### 4.1 Password Hashing

> [!IMPORTANT]
> Password hashing is the single most critical protection against credential exposure in a data breach. Choosing the wrong algorithm here renders all other security measures moot.

#### Overview

SecureVault provides a multi-algorithm password hashing interface that supports both modern memory-hard functions and legacy algorithms. The module is designed to educate teams by clearly labeling which algorithms are production-safe and which are provided for legacy compatibility only.

#### Supported Algorithms

**Argon2** *(Recommended — PHC Winner 2015)*
- The gold standard for modern password hashing, winner of the Password Hashing Competition.
- Three variants: **Argon2id** (default, hybrid resistance), **Argon2i** (side-channel resistant), **Argon2d** (GPU-resistant).
- Configurable memory cost (default: 64 MB), parallelism, and iteration count.
- Automatically embeds the salt in the output hash string — no separate salt management required.
- **Use case:** New user account systems, credential stores, any greenfield project.

**bcrypt** *(Acceptable — Wide Legacy Support)*
- Designed in 1999; still considered secure when used with a cost factor of 12 or higher.
- Internally uses a 128-bit random salt; output is a self-contained 60-character hash string.
- Maximum input length is 72 bytes — SecureVault validates and warns on longer passwords.
- **Use case:** Systems already using bcrypt that cannot migrate without re-hashing all users.

**SHA-256** *(Weak for Passwords — Provided for Data Integrity Use Cases)*
- A cryptographic hash function from the SHA-2 family; NIST-approved for data integrity and digital signatures.
- **Not suitable for direct password storage** — no salt, no work factor, can be computed at ~10 billion hashes/second on GPUs.
- SecureVault displays a prominent warning when this algorithm is selected for password input.
- **Legitimate use case:** Hashing file contents for integrity verification, generating deterministic identifiers.

**SHA-1** *(Deprecated — Legacy Only)*
- Cryptographically broken since 2017 (SHAttered collision attack). Included solely for compatibility with legacy systems.
- SecureVault renders a full deprecation warning and blocks usage in production mode unless explicitly overridden.
- **Use case:** Verifying checksums published by old systems; never for new password storage.

**MD5** *(Critically Deprecated — Provided for Educational and Legacy Verification Only)*
- MD5 has been fully broken since 2004. Collisions can be generated in seconds on a laptop.
- Included to demonstrate why weak algorithms are dangerous and to allow legacy hash verification workflows.
- SecureVault blocks MD5 for any password-related purpose in production mode and shows a full-screen alert.
- **Use case:** Checksum verification for non-security-critical file deduplication only.

#### How It Works

```
User Input (password + algorithm choice)
        │
        ▼
  Input Validation & Sanitization
        │
        ▼
  Algorithm Router
   ├─ Argon2  → argon2-cffi (argon2id variant, salt auto-generated)
   ├─ bcrypt  → bcrypt library (cost=12, salt auto-generated)
   ├─ SHA-256 → hashlib.sha256 + warning flag
   ├─ SHA-1   → hashlib.sha1  + deprecation flag
   └─ MD5     → hashlib.md5   + critical warning flag
        │
        ▼
  Hash Output + Algorithm Metadata + Warning Level
        │
        ▼
  Activity Log Entry (timestamp, algorithm, warning_level)
```

---

### 4.2 File Encryption & Decryption

> [!NOTE]
> AES-256-GCM provides **authenticated encryption**: it simultaneously ensures confidentiality (no one can read the file without the key) and integrity (any tampering with the ciphertext is detected on decryption).

#### Overview

SecureVault's file encryption module uses **AES-256-GCM (Advanced Encryption Standard, 256-bit key, Galois/Counter Mode)** — the same construction used by TLS 1.3, Google's internal infrastructure, and the U.S. government for TOP SECRET data.

#### Why AES-256-GCM?

| Property | AES-256-GCM | AES-128-CBC |
|---|---|---|
| Key length | 256 bits | 128 bits |
| Authentication | Built-in GCM tag | Requires separate HMAC |
| Nonce reuse safety | Catastrophic if reused (SecureVault generates fresh nonce per file) | Less catastrophic |
| Performance | Hardware-accelerated (AES-NI) | Hardware-accelerated |
| NIST Status | Recommended | Acceptable |

#### Encryption Process

1. **Key derivation:** The user provides a passphrase or a pre-generated key. If a passphrase is used, SecureVault derives a 256-bit key using PBKDF2-HMAC-SHA256 with a random 16-byte salt and 310,000 iterations (NIST 2023 recommendation).
2. **Nonce generation:** A cryptographically secure 12-byte (96-bit) nonce is generated fresh per file using `os.urandom(12)`. This nonce is non-secret and prepended to the ciphertext output.
3. **Encryption:** The plaintext file bytes are encrypted using `cryptography.hazmat.primitives.ciphers.aead.AESGCM`. GCM mode produces both ciphertext and a 16-byte authentication tag.
4. **Output format:** `[salt (16 bytes)] + [nonce (12 bytes)] + [GCM tag (16 bytes)] + [ciphertext]` — a single self-contained encrypted blob.
5. **Secure memory cleanup:** The raw key material is explicitly zeroed in memory after use.

#### Decryption Process

1. The encrypted blob is parsed to extract salt, nonce, and ciphertext+tag.
2. The key is re-derived from the passphrase using the extracted salt.
3. AESGCM decryption authenticates the GCM tag first. If the file has been tampered with, decryption raises an `InvalidTag` exception before exposing any plaintext.
4. The original file bytes are returned only if authentication succeeds.

#### File Size & Format Support

SecureVault encrypts arbitrary binary files (documents, images, databases, archives) up to the configured upload limit. The encrypted output is a `.vault` binary file with a `.vault` extension, retaining the original filename as metadata inside the header.

---

### 4.3 Hash Comparison

> [!CAUTION]
> Never compare hashes or tokens using Python's `==` operator in a security context. The `==` operator short-circuits on the first mismatched character, leaking information about how many characters match — a timing side-channel that allows byte-by-byte secret reconstruction.

#### Overview

SecureVault's hash comparison module provides a **timing-safe equality check** for comparing cryptographic hashes, tokens, HMACs, or any secret string where constant-time behavior is required.

#### The Timing Attack Explained

Consider the following vulnerable comparison:

```python
# VULNERABLE — Do NOT do this
if user_provided_token == stored_token:
    grant_access()
```

Python's `==` returns `False` as soon as it finds the first differing byte. An attacker who can measure response times with microsecond precision can:
1. Send `AAAA...` and measure how long `==` takes (very fast — first byte differs).
2. Send `BAAA...` and observe a slightly longer time (first byte matches!).
3. Repeat for each subsequent byte until the full token is reconstructed.

This attack is practical against remote APIs over local networks and has been demonstrated against real production systems.

#### SecureVault's Solution

```python
import hmac

def secure_compare(val_a: str, val_b: str) -> bool:
    return hmac.compare_digest(
        val_a.encode('utf-8'),
        val_b.encode('utf-8')
    )
```

`hmac.compare_digest` runs in **O(n) time regardless of where the first mismatch occurs**, making every comparison take the same amount of time. This eliminates the timing channel entirely.

#### Use Cases

- Comparing a password reset token from a URL against the stored token
- Verifying a submitted HMAC against a computed HMAC
- Checking API keys and Bearer tokens
- Validating webhook signatures from third-party services (Stripe, GitHub, etc.)

#### SecureVault Interface

The module accepts two hash strings, normalizes encoding, performs `hmac.compare_digest`, and returns a boolean result along with an audit log entry that records the comparison event without logging the actual values.

---

### 4.4 HMAC Verification

> [!NOTE]
> HMAC (Hash-based Message Authentication Code) proves both **authenticity** (the message came from someone who holds the secret key) and **integrity** (the message was not modified in transit).

#### Overview

SecureVault's HMAC module implements **HMAC-SHA256** — the construction standardized in RFC 2104 and widely used for webhook signature verification, API request signing, and secure token generation.

#### Why HMAC?

A naive approach to message integrity might be to append a hash: `SHA256(message)`. But this is forgeable — an attacker who knows the hash function can compute `SHA256(tampered_message)`. HMAC solves this by mixing in a secret key that only authorized parties possess:

```
HMAC(key, message) = SHA256((key ⊕ opad) ‖ SHA256((key ⊕ ipad) ‖ message))
```

Without knowledge of `key`, it is computationally infeasible to produce a valid HMAC for any message, even if the attacker has seen valid (message, HMAC) pairs.

#### HMAC Generation

1. User provides: **message** (arbitrary string or bytes) + **secret key**
2. SecureVault computes: `hmac.new(key.encode(), message.encode(), hashlib.sha256).hexdigest()`
3. Output: a 64-character hex-encoded HMAC string

#### HMAC Verification

1. User provides: **message** + **secret key** + **HMAC to verify**
2. SecureVault re-computes the HMAC independently
3. Comparison is performed using `hmac.compare_digest` (timing-safe — see §4.3)
4. Returns: `VALID` or `INVALID` with structured metadata

#### Real-World Example: Webhook Verification

```
GitHub sends POST /webhook
  Headers: X-Hub-Signature-256: sha256=abc123...
  Body: { "ref": "refs/heads/main", ... }

SecureVault verifies:
  HMAC-SHA256(webhook_secret, body) == abc123...  → VALID ✓
```

If the webhook body was tampered with in transit, the HMAC will not match and the request is rejected.

#### Use Cases

- Verifying webhook payloads (GitHub, Stripe, Shopify, Twilio)
- Signing and verifying API requests
- Generating secure, verifiable session tokens
- Message integrity in internal microservice communication

---

### 4.5 Secure Key Generation

> [!IMPORTANT]
> `random.randint()`, `random.choice()`, and similar functions from Python's `random` module are **cryptographically insecure**. They must never be used to generate passwords, keys, tokens, or nonces.

#### Overview

SecureVault's key generation module uses Python's `secrets` module — a cryptographically secure wrapper around `os.urandom()`, which draws entropy directly from the operating system's CSPRNG (Cryptographically Secure Pseudo-Random Number Generator). On Linux this is `/dev/urandom`; on Windows it is `CryptGenRandom`.

#### Why `secrets` and Not `random`?

| Property | `secrets` module | `random` module |
|---|---|---|
| Entropy source | OS CSPRNG (`os.urandom`) | Mersenne Twister PRNG |
| Seed | Unpredictable hardware entropy | Often system time |
| Predictability | Computationally infeasible to predict | Predictable if seed is known |
| NIST approval | Yes | No (not for security use) |
| Use case | Keys, tokens, passwords, nonces | Simulations, games, shuffles |

#### Key Generation Capabilities

**Random Hex Keys**
```python
secrets.token_hex(32)  # → 64-char hex string (256 bits of entropy)
```
Suitable for: AES-256 keys, HMAC secrets, database encryption keys.

**URL-Safe Base64 Tokens**
```python
secrets.token_urlsafe(32)  # → 43-char base64url string
```
Suitable for: Password reset links, email verification tokens, OAuth state parameters, session tokens.

**Secure Random Passwords**
```python
alphabet = string.ascii_letters + string.digits + string.punctuation
password = ''.join(secrets.choice(alphabet) for _ in range(length))
```
SecureVault generates passwords with configurable length (default: 24 characters) and character set, ensuring minimum entropy requirements are met before returning.

**Cryptographic Nonces**
```python
os.urandom(12)  # 96-bit nonce for AES-GCM
os.urandom(16)  # 128-bit nonce/IV for other modes
```

#### Entropy Estimation

SecureVault displays the estimated bit-entropy of each generated value alongside the key, helping users understand the security margin:

| Output Type | Length | Entropy |
|---|---|---|
| Hex token | 32 bytes | 256 bits |
| URL-safe token | 32 bytes | 256 bits |
| Alphanumeric password | 24 chars | ~143 bits |
| Full ASCII password | 24 chars | ~157 bits |

Values above 128 bits are considered secure against brute-force for the foreseeable future.

---

### 4.6 Security Dashboard

> [!NOTE]
> The Security Dashboard provides real-time operational visibility into all cryptographic activity within the platform — a critical feature for security audits, compliance reporting, and anomaly detection.

#### Overview

The Security Dashboard is a web-based analytics and monitoring interface built with **Chart.js**, **Bootstrap 5**, and **Flask**. It aggregates data from the platform's audit log and presents it through interactive visualizations and filterable tables.

#### Dashboard Panels

**Operations Summary (at-a-glance KPIs)**
- Total cryptographic operations performed (all time / last 24h / last 7d)
- Operations broken down by type: Hashing, Encryption, Decryption, Key Generation, HMAC, Comparison
- Security warning counts by severity: Critical / Warning / Info
- System health indicators: uptime, error rate, average operation latency

**Algorithm Usage Distribution (Doughnut Chart)**
- Visual breakdown of which hashing algorithms are in active use
- Highlights if deprecated algorithms (MD5, SHA-1) account for a significant share
- Actionable alert if >10% of hash operations use deprecated algorithms

**Operations Over Time (Line / Bar Chart)**
- 7-day and 30-day time-series views of operation volume by type
- Spike detection for unusual activity patterns (e.g., sudden surge in key generation may indicate automated abuse)

**Activity Log (Filterable Table)**

Each log entry captures:

| Field | Description |
|---|---|
| `timestamp` | ISO 8601 UTC timestamp of the operation |
| `operation` | Type (hash, encrypt, decrypt, compare, keygen, hmac) |
| `algorithm` | Algorithm used (argon2, bcrypt, aes-256-gcm, sha256, etc.) |
| `status` | `success`, `failure`, `warning` |
| `warning_level` | `none`, `info`, `warning`, `critical` |
| `details` | Human-readable description (never contains secret values) |
| `session_id` | Anonymized session identifier for correlation |

Logs are filterable by operation type, date range, algorithm, and status. Export is available in JSON and CSV formats for SIEM integration.

**Security Alerts Feed**
- Real-time feed of security-relevant events
- Examples: use of MD5 for password hashing → Critical alert; file decryption failure (tampered file) → Warning alert
- Alerts include remediation guidance links

**Key Generation Audit Trail**
- Logs metadata for each key generation event (type, length, entropy estimate) without logging the actual key value
- Supports compliance requirements (SOC 2, ISO 27001) that mandate evidence of key management practices

---

## 5. Target Users

SecureVault is designed to serve three primary user segments, each with distinct needs and usage patterns.

### 5.1 Software Developers & DevSecOps Engineers

**Profile:** Backend developers, full-stack engineers, and DevSecOps practitioners integrating security features into applications.

**Pain points addressed:**
- Uncertainty about which cryptographic algorithm to choose
- Difficulty implementing algorithms correctly from documentation alone
- No easy way to test cryptographic operations interactively before writing code

**How they use SecureVault:**
- Interactive prototyping of hash functions before integrating into an application
- Generating secure keys and tokens during development and testing
- Verifying that their HMAC implementation matches SecureVault's (cross-validation)
- Encrypting sensitive configuration files or test datasets

---

### 5.2 Security Engineers & Penetration Testers

**Profile:** Information security professionals conducting security reviews, audits, and penetration tests.

**Pain points addressed:**
- Need to quickly test whether a system uses timing-safe comparisons
- Require a trusted reference implementation for cryptographic operations during red team exercises
- Need to generate test vectors for cryptographic validation

**How they use SecureVault:**
- Generating known-good hash values to test a target system's password verification
- Producing HMAC test vectors to validate webhook signature implementations
- Using the Security Dashboard to analyze cryptographic hygiene across a system under review
- Demonstrating the danger of MD5/SHA-1 to stakeholders in a controlled environment

---

### 5.3 Organizations & Compliance Teams

**Profile:** IT managers, CISOs, compliance officers, and organizations subject to regulatory frameworks (GDPR, HIPAA, PCI-DSS, SOC 2).

**Pain points addressed:**
- Need to demonstrate that sensitive data is encrypted at rest and in transit
- Regulatory requirement to audit cryptographic algorithm usage and key management
- Need to identify and remediate use of deprecated algorithms across their technology stack

**How they use SecureVault:**
- Using the Security Dashboard's audit logs as evidence for compliance audits
- Identifying deprecated algorithm usage via the algorithm distribution chart
- Exporting activity logs for SIEM integration (Splunk, Datadog, Elastic)
- Encrypting sensitive documents (contracts, PII) using the file encryption module

---

### 5.4 Students & Educators

**Profile:** Computer science students, cybersecurity course instructors, and self-learners exploring applied cryptography.

**Pain points addressed:**
- Cryptography concepts are abstract; hands-on tools accelerate understanding
- Lab environments with real cryptographic primitives are time-consuming to set up

**How they use SecureVault:**
- Comparing the output and security properties of MD5 vs. SHA-256 vs. Argon2 side by side
- Understanding why timing-safe comparison matters through interactive demonstration
- Learning about HMAC by generating and verifying their own signatures
- Exploring how AES-256-GCM encryption output changes with different keys and nonces

---

## 6. Project Scope & Limitations

### 6.1 In Scope

| Area | Included |
|---|---|
| Password hashing | Argon2id, bcrypt, SHA-256, SHA-1, MD5 (with warnings) |
| Symmetric encryption | AES-256-GCM file encryption and decryption |
| Hash comparison | Timing-safe comparison via `hmac.compare_digest` |
| MAC generation | HMAC-SHA256 generation and verification |
| Key/token generation | Hex keys, URL-safe tokens, secure passwords |
| Audit logging | Per-operation logs (no plaintext secrets logged) |
| Security Dashboard | Charts, activity log, algorithm usage, alert feed |
| Web interface | Flask-based UI with Bootstrap 5 |
| API | REST endpoints for all cryptographic operations |

### 6.2 Out of Scope (Current Version)

> [!WARNING]
> The following capabilities are intentionally excluded from v1.0 to maintain a focused, well-tested scope. Attempting to use SecureVault for these purposes is not supported.

- **Asymmetric cryptography:** RSA, ECC, Ed25519, X25519 key pairs; digital signatures; public-key encryption. These require complex key management infrastructure not present in v1.0.
- **TLS/SSL certificate management:** SecureVault does not issue, sign, or manage X.509 certificates.
- **Key Management Service (KMS):** Persistent, encrypted key storage with access controls is planned for v2.0. Currently, SecureVault does not store user keys.
- **Multi-user authentication:** SecureVault v1.0 does not implement user accounts, roles, or multi-tenancy. It operates as a single-tenant tool.
- **HSM / hardware security module integration:** Hardware-backed key storage and operations are not supported.
- **Post-quantum cryptography:** Algorithms such as CRYSTALS-Kyber and CRYSTALS-Dilithium are not yet included, pending broader library maturity.
- **Real-time streaming encryption:** The current file encryption module loads the entire file into memory. Very large files (>500 MB) may cause memory pressure.
- **Blockchain or distributed ledger operations**
- **Steganography or obfuscation tools**

### 6.3 Known Limitations

1. **In-memory key handling:** Encryption keys are held in Python process memory during operations. While SecureVault zero-fills key variables after use, Python's garbage collector does not guarantee immediate memory reclamation. This is a known limitation of pure-Python cryptographic implementations.

2. **Single-process deployment:** The v1.0 Flask application is not designed for horizontal scaling without a shared session store and centralized audit log backend. High-volume production deployments should wait for v2.0's distributed architecture.

3. **No key escrow:** If a user loses their encryption passphrase, the encrypted file cannot be recovered. SecureVault does not implement key escrow or recovery mechanisms.

4. **Audit log integrity:** Activity logs in v1.0 are stored locally and are not cryptographically signed. A privileged attacker with filesystem access could modify log entries. Cryptographically chained audit logs are planned for v2.0.

5. **Browser-side security:** SecureVault's web interface transmits data between the browser and Flask backend. Deployments must run behind HTTPS (TLS 1.2 or later). Running over plain HTTP is insecure.

---

## 7. Future Enhancements

The following features are on the SecureVault roadmap, ordered by development priority.

### 7.1 Short-Term (v1.1 — v1.2)

| Feature | Description |
|---|---|
| **Signed audit logs** | Cryptographically chain audit log entries using HMAC so tampering is detectable |
| **REST API expansion** | Full OpenAPI 3.0 specification and API key authentication for all endpoints |
| **CLI tool** | `securevault` command-line interface for scripting and CI/CD pipeline integration |
| **Argon2 parameter tuning wizard** | Interactive guide to calibrate Argon2 memory/time cost for target hardware |
| **File metadata preservation** | Retain original filename, MIME type, and modification timestamp in encrypted output |
| **Batch operations** | Encrypt or hash multiple files in a single API call |

### 7.2 Medium-Term (v2.0)

| Feature | Description |
|---|---|
| **Multi-user accounts & RBAC** | User registration, login, role-based access control (admin, operator, auditor) |
| **Persistent Key Vault** | Encrypted key storage with master password protection and key rotation |
| **Asymmetric cryptography** | RSA-4096 and Ed25519 key pair generation, signing, and verification |
| **Distributed audit log** | Append-only, cryptographically chained log stored in a dedicated backend |
| **SIEM integration** | Native Splunk, Datadog, and Elastic Beats connectors for log streaming |
| **Secrets rotation policies** | Scheduled automatic rotation of stored keys with configurable retention |
| **HMAC-SHA512 & BLAKE3** | Additional MAC algorithms for specialized use cases |

### 7.3 Long-Term (v3.0 and Beyond)

| Feature | Description |
|---|---|
| **Post-quantum cryptography** | CRYSTALS-Kyber (key encapsulation) and CRYSTALS-Dilithium (digital signatures) per NIST PQC standards |
| **HSM integration** | PKCS#11 interface to hardware security modules (AWS CloudHSM, Thales, nCipher) for key operations |
| **Zero-knowledge proofs** | Allow users to prove knowledge of a password without transmitting or revealing it |
| **Homomorphic encryption preview** | Experimental support for computing on encrypted data without decrypting |
| **Federated identity** | SAML 2.0 / OIDC integration for enterprise SSO |
| **Compliance report generator** | Auto-generate audit-ready reports mapped to NIST 800-53, ISO 27001, PCI-DSS, HIPAA controls |
| **Threat intelligence integration** | Cross-reference hashed credentials against HaveIBeenPwned and NIST Bad Passwords lists |
| **Mobile SDK** | iOS and Android SDKs exposing SecureVault's cryptographic primitives to mobile developers |

---

## Appendix: Cryptographic Standards Reference

| Algorithm | Standard | Status |
|---|---|---|
| Argon2id | RFC 9106 (2021) | ✅ Recommended |
| bcrypt | Niels Provos & David Mazières, 1999 | ✅ Acceptable (cost ≥ 12) |
| AES-256-GCM | NIST SP 800-38D | ✅ Recommended |
| HMAC-SHA256 | RFC 2104, FIPS 198-1 | ✅ Recommended |
| SHA-256 | FIPS 180-4 | ✅ Recommended (data integrity only) |
| SHA-1 | FIPS 180-4 (deprecated 2011) | ⚠️ Deprecated — collision attacks known |
| MD5 | RFC 1321 (1992) | ❌ Broken — collisions trivial |
| `secrets` module | Python 3.6+, PEP 506 | ✅ Recommended |
| `random` module | Python stdlib | ❌ Not for cryptographic use |

---

*SecureVault is developed with a commitment to cryptographic correctness, transparency, and education. Security is not a feature — it is the foundation.*

---

**Document maintained by:** SecureVault Engineering Team  
**Review cycle:** Quarterly  
**Next review date:** February 2027
