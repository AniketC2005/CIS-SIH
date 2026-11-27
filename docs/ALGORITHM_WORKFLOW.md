# SecureVault — Algorithm Workflow Documentation

> **Version:** 1.0.0  
> **Last Updated:** 2026-11-26  
> **Scope:** Cryptographic algorithm workflows for every core SecureVault operation

---

## Table of Contents

1. [User Registration & Login](#1-user-registration--login)
2. [Password Hashing Flow](#2-password-hashing-flow)
3. [File Encryption Flow](#3-file-encryption-flow)
4. [File Decryption Flow](#4-file-decryption-flow)
5. [Hash Comparison Flow](#5-hash-comparison-flow)
6. [HMAC Generation & Verification Flow](#6-hmac-generation--verification-flow)
7. [Secure Key Generation Flow](#7-secure-key-generation-flow)

---

## 1. User Registration & Login

### Overview

User registration stores an Argon2id-hashed password together with a unique salt. Login re-derives the hash and, on success, mints a cryptographically random session token that is returned to the client and stored server-side.

---

### 1.1 Registration

#### Input → Process → Output

| Stage | Detail |
|---|---|
| **Input** | `username` (string), `password` (plaintext string) |
| **Process** | Validate inputs → generate salt → hash password with Argon2id → persist `{username, salt, hash}` |
| **Output** | User record stored in DB; success/failure response |

#### Step-by-Step

1. **Validate inputs** — enforce minimum password length (≥ 12 chars), non-empty username, disallow duplicate usernames.
2. **Generate salt** — produce 16 bytes of cryptographically random data via `os.urandom(16)`.
3. **Hash password** — run Argon2id with parameters `time_cost=3`, `memory_cost=65536` (64 MiB), `parallelism=4`, `hash_len=32`, feeding `(password_bytes, salt)`.
4. **Encode output** — Base64-encode the resulting 32-byte hash for safe storage.
5. **Persist record** — write `{username, base64_salt, base64_hash, created_at}` to the credential store (database or secure file).
6. **Return response** — return `201 Created` on success; never echo the hash.

#### Security Notes

- **Argon2id** is the Password Hashing Competition winner; it combines resistance to GPU attacks (Argon2d) and side-channel attacks (Argon2i).
- The salt is **per-user and random** — prevents rainbow-table and precomputation attacks.
- Minimum `memory_cost=65536` KiB forces expensive memory allocation, defeating ASICs.
- Never log, transmit, or store the plaintext password past the entry point.

#### Python Pseudocode

```python
import os
import base64
from argon2.low_level import hash_secret_raw, Type

def register_user(username: str, password: str) -> dict:
    # 1. Validate
    if len(password) < 12:
        raise ValueError("Password too short")
    if user_exists(username):
        raise ValueError("Username already taken")

    # 2. Generate salt
    salt = os.urandom(16)                          # 128-bit random salt

    # 3. Argon2id hash
    password_bytes = password.encode("utf-8")
    raw_hash = hash_secret_raw(
        secret=password_bytes,
        salt=salt,
        time_cost=3,
        memory_cost=65536,
        parallelism=4,
        hash_len=32,
        type=Type.ID,                              # Argon2id
    )

    # 4. Encode for storage
    b64_salt = base64.b64encode(salt).decode()
    b64_hash = base64.b64encode(raw_hash).decode()

    # 5. Persist
    store_user(username, b64_salt, b64_hash)

    return {"status": "registered", "username": username}
```

---

### 1.2 Login & Session Token Generation

#### Input → Process → Output

| Stage | Detail |
|---|---|
| **Input** | `username`, `password` (plaintext) |
| **Process** | Load stored credentials → re-derive Argon2id hash → constant-time compare → generate session token |
| **Output** | `session_token` (opaque 32-byte hex string) on success; `401 Unauthorized` on failure |

#### Step-by-Step

1. **Load credentials** — retrieve `{base64_salt, base64_hash}` for the given username; if not found, run a dummy hash to prevent user-enumeration via timing.
2. **Re-derive hash** — decode salt from Base64, re-run Argon2id with the same parameters against the submitted password.
3. **Constant-time compare** — use `hmac.compare_digest(stored_hash_bytes, derived_hash_bytes)` to prevent timing attacks.
4. **Generate session token** — on success, call `secrets.token_bytes(32)` and hex-encode to produce a 64-character token.
5. **Store token** — persist `{token_hash, username, expires_at}` server-side (store a SHA-256 hash of the token, not the raw token).
6. **Return token** — send token to the client over TLS; set `HttpOnly` and `Secure` cookie flags if web-based.
7. **Invalidate on logout** — delete the stored token hash to prevent replay attacks.

#### Security Notes

- **Never** short-circuit the hash comparison on a missing user — always compute a dummy hash to equalize response time.
- Session tokens are **single-use** secrets; store only their SHA-256 hash server-side (similar to storing password hashes).
- Tokens should carry an expiration (`expires_at`) and be rotated on privilege escalation.

#### Python Pseudocode

```python
import hmac
import secrets
import hashlib
import base64
from argon2.low_level import hash_secret_raw, Type

ARGON2_PARAMS = dict(time_cost=3, memory_cost=65536, parallelism=4, hash_len=32, type=Type.ID)

def login_user(username: str, password: str) -> str:
    record = load_user(username)                   # None if not found
    dummy_salt = os.urandom(16)                    # used if user absent

    salt = base64.b64decode(record["salt"]) if record else dummy_salt
    stored_hash = base64.b64decode(record["hash"]) if record else b"\x00" * 32

    # Re-derive hash (always runs to avoid timing leak)
    derived = hash_secret_raw(
        secret=password.encode("utf-8"),
        salt=salt,
        **ARGON2_PARAMS
    )

    # Constant-time comparison
    if not record or not hmac.compare_digest(stored_hash, derived):
        raise AuthError("Invalid credentials")

    # Generate session token
    raw_token = secrets.token_bytes(32)            # 256 bits of entropy
    token_hex = raw_token.hex()                    # 64-char string for the client

    # Store only the hash of the token server-side
    token_hash = hashlib.sha256(raw_token).hexdigest()
    store_session(token_hash, username, expires_in_seconds=3600)

    return token_hex
```

---

## 2. Password Hashing Flow

### Overview

SecureVault exposes multiple hash algorithms for educational demonstration. Each algorithm is applied to an input password, with outputs returned as hex-encoded digests.

---

### Algorithm Comparison Table

| Algorithm | Output Size | Salt | Iterations | Recommended For |
|---|---|---|---|---|
| MD5 | 128 bits (16 B) | No | 1 | ❌ Legacy only — broken |
| SHA-1 | 160 bits (20 B) | No | 1 | ❌ Deprecated — collision-prone |
| SHA-256 | 256 bits (32 B) | No | 1 | General-purpose checksums only |
| bcrypt | 184 bits (23 B) | Yes (built-in) | 2^cost | ✅ Password hashing |
| Argon2id | Configurable | Yes (explicit) | Configurable | ✅ Password hashing (preferred) |

---

### Input → Process → Output

| Stage | Detail |
|---|---|
| **Input** | `password` (string), `algorithm` (enum: `md5 \| sha1 \| sha256 \| bcrypt \| argon2`) |
| **Process** | Select algorithm → apply hash function → encode result |
| **Output** | Hex or encoded digest string |

### Step-by-Step

1. **Encode input** — convert the plaintext password to `UTF-8` bytes.
2. **Select algorithm** — route to the appropriate hash function.
3. **For MD5 / SHA-1 / SHA-256** — call `hashlib.<algo>(input_bytes).hexdigest()`.
4. **For bcrypt** — generate a random 16-byte salt (embedded in the output), run Blowfish-based key schedule for `2^cost` rounds, return 60-char encoded string.
5. **For Argon2id** — generate explicit 16-byte salt, run memory-hard Argon2id function, Base64-encode the hash + salt into an encoded string.
6. **Return digest** — return the encoded hash; never return the plaintext.

### Security Notes

- **MD5 and SHA-1** are cryptographically broken — collision attacks are feasible. Include them only for legacy compatibility demonstration; never use for new password storage.
- **SHA-256** is collision-resistant but lacks a work factor and salt — unsuitable for passwords without iterative application (e.g., PBKDF2).
- **bcrypt** embeds the salt in its output, making storage simpler, but its 72-byte input limit can truncate long passwords.
- **Argon2id** is the gold standard: memory-hard, parallelism-configurable, explicit salt.

### Python Pseudocode

```python
import hashlib
import bcrypt
import base64
import os
from argon2.low_level import hash_secret_raw, Type

def hash_password(password: str, algorithm: str) -> str:
    pw_bytes = password.encode("utf-8")

    if algorithm == "md5":
        return hashlib.md5(pw_bytes).hexdigest()

    elif algorithm == "sha1":
        return hashlib.sha1(pw_bytes).hexdigest()

    elif algorithm == "sha256":
        return hashlib.sha256(pw_bytes).hexdigest()

    elif algorithm == "bcrypt":
        salt = bcrypt.gensalt(rounds=12)           # 2^12 = 4096 rounds
        hashed = bcrypt.hashpw(pw_bytes, salt)
        return hashed.decode("utf-8")              # 60-char encoded string

    elif algorithm == "argon2":
        salt = os.urandom(16)
        raw = hash_secret_raw(
            secret=pw_bytes,
            salt=salt,
            time_cost=3,
            memory_cost=65536,
            parallelism=4,
            hash_len=32,
            type=Type.ID
        )
        # Encode as "$argon2id$v=19$...$<salt_b64>$<hash_b64>"
        b64_salt = base64.b64encode(salt).decode()
        b64_hash = base64.b64encode(raw).decode()
        return f"$argon2id$v=19$m=65536,t=3,p=4${b64_salt}${b64_hash}"

    else:
        raise ValueError(f"Unsupported algorithm: {algorithm}")
```

---

## 3. File Encryption Flow

### Overview

Files are encrypted using **AES-256-GCM** (Authenticated Encryption with Associated Data). A unique 256-bit key is derived from a user passphrase via **PBKDF2-HMAC-SHA256**, and each encryption operation generates a fresh random nonce. The ciphertext, nonce, and GCM authentication tag are stored together.

---

### Input → Process → Output

| Stage | Detail |
|---|---|
| **Input** | `plaintext_file` (bytes), `passphrase` (string), optional `associated_data` (bytes) |
| **Process** | Key derivation → nonce generation → AES-256-GCM encrypt → assemble envelope |
| **Output** | Binary envelope: `[salt (16 B) | nonce (12 B) | tag (16 B) | ciphertext (N B)]` |

### Step-by-Step

1. **Read plaintext** — load the target file into memory as bytes.
2. **Generate salt** — produce 16 random bytes via `os.urandom(16)` for PBKDF2 key derivation.
3. **Derive key** — run `PBKDF2-HMAC-SHA256(passphrase, salt, iterations=600_000, dklen=32)` to produce a 256-bit AES key.
4. **Generate nonce** — produce 12 random bytes via `os.urandom(12)` as the GCM nonce (IV). **Never reuse a nonce with the same key.**
5. **Instantiate cipher** — create an AES-GCM cipher object with the derived key and nonce.
6. **Optionally bind AAD** — if `associated_data` is provided (e.g., filename, metadata), authenticate it without encrypting.
7. **Encrypt** — call `cipher.encrypt_and_digest(plaintext_bytes)` to get `(ciphertext, tag)`. GCM produces a 16-byte authentication tag.
8. **Assemble envelope** — concatenate `salt + nonce + tag + ciphertext` into a single binary blob.
9. **Write to disk** — save the envelope to `<original_name>.enc`; optionally Base64-encode for text transport.

### Security Notes

- **AES-256-GCM** provides both confidentiality and integrity — the 16-byte tag detects any tampering.
- The **nonce must be unique** per encryption with the same key; using a 96-bit random nonce gives negligible collision probability for up to ~2^32 messages.
- **PBKDF2 with 600,000 iterations** aligns with NIST SP 800-132 recommendations for 2023+.
- Associated Data (AAD) binds metadata (e.g., filename) to the ciphertext — an attacker cannot swap the file's metadata without detection.
- The salt and nonce are **not secret** — they are stored in plaintext in the envelope.

### Python Pseudocode

```python
import os
import hashlib
from Crypto.Cipher import AES

PBKDF2_ITERATIONS = 600_000
SALT_LEN  = 16    # bytes
NONCE_LEN = 12    # bytes (96 bits) — optimal for GCM
TAG_LEN   = 16    # bytes (128-bit authentication tag)
KEY_LEN   = 32    # bytes (AES-256)

def encrypt_file(plaintext_bytes: bytes, passphrase: str,
                 associated_data: bytes = b"") -> bytes:
    # Step 2: Salt
    salt = os.urandom(SALT_LEN)

    # Step 3: Key derivation
    key = hashlib.pbkdf2_hmac(
        hash_name="sha256",
        password=passphrase.encode("utf-8"),
        salt=salt,
        iterations=PBKDF2_ITERATIONS,
        dklen=KEY_LEN,
    )

    # Step 4: Nonce
    nonce = os.urandom(NONCE_LEN)

    # Step 5-7: AES-256-GCM encrypt
    cipher = AES.new(key, AES.MODE_GCM, nonce=nonce)
    if associated_data:
        cipher.update(associated_data)             # bind AAD
    ciphertext, tag = cipher.encrypt_and_digest(plaintext_bytes)

    # Step 8: Assemble envelope
    envelope = salt + nonce + tag + ciphertext
    return envelope                                # write this to <file>.enc
```

---

## 4. File Decryption Flow

### Overview

Decryption is the strict inverse of encryption. The envelope is parsed to extract the salt, nonce, and tag; the key is re-derived from the passphrase; GCM decryption verifies the tag before returning any plaintext.

---

### Input → Process → Output

| Stage | Detail |
|---|---|
| **Input** | `encrypted_envelope` (bytes), `passphrase` (string), optional `associated_data` (bytes) |
| **Process** | Parse envelope → re-derive key → verify GCM tag → decrypt |
| **Output** | `plaintext_bytes` on success; `ValueError` (tag mismatch) on integrity failure |

### Step-by-Step

1. **Load envelope** — read the `.enc` file bytes.
2. **Parse components** — slice the envelope:
   - bytes `[0:16]` → `salt`
   - bytes `[16:28]` → `nonce`
   - bytes `[28:44]` → `tag`
   - bytes `[44:]` → `ciphertext`
3. **Re-derive key** — run the same `PBKDF2-HMAC-SHA256(passphrase, salt, 600_000, 32)` to reproduce the AES key.
4. **Instantiate cipher** — create AES-GCM cipher with the derived key and extracted nonce.
5. **Bind AAD** — if `associated_data` was used during encryption, call `cipher.update(associated_data)` before decryption.
6. **Decrypt and verify** — call `cipher.decrypt_and_verify(ciphertext, tag)`. GCM **authenticates the tag first** before exposing any plaintext; raises `ValueError` on mismatch.
7. **Return plaintext** — return the decrypted bytes; write to the original filename.

### Security Notes

- **Tag verification is atomic** — `decrypt_and_verify` does not return partial plaintext if the tag fails; this prevents padding-oracle-style attacks.
- If decryption raises `ValueError`, **discard all output** — the ciphertext or tag has been tampered with.
- An incorrect passphrase will produce a different key, yielding a tag mismatch — the error is indistinguishable from tampering (by design).
- Never attempt to decrypt without verifying the tag — raw AES-CTR (what GCM uses internally) has no integrity check on its own.

### Python Pseudocode

```python
import hashlib
from Crypto.Cipher import AES

PBKDF2_ITERATIONS = 600_000
SALT_LEN  = 16
NONCE_LEN = 12
TAG_LEN   = 16
KEY_LEN   = 32

def decrypt_file(envelope: bytes, passphrase: str,
                 associated_data: bytes = b"") -> bytes:
    # Step 2: Parse envelope
    salt       = envelope[0:SALT_LEN]
    nonce      = envelope[SALT_LEN : SALT_LEN + NONCE_LEN]
    tag        = envelope[SALT_LEN + NONCE_LEN : SALT_LEN + NONCE_LEN + TAG_LEN]
    ciphertext = envelope[SALT_LEN + NONCE_LEN + TAG_LEN :]

    # Step 3: Re-derive key
    key = hashlib.pbkdf2_hmac(
        hash_name="sha256",
        password=passphrase.encode("utf-8"),
        salt=salt,
        iterations=PBKDF2_ITERATIONS,
        dklen=KEY_LEN,
    )

    # Step 4-5: AES-256-GCM cipher
    cipher = AES.new(key, AES.MODE_GCM, nonce=nonce)
    if associated_data:
        cipher.update(associated_data)

    # Step 6: Decrypt and verify (raises ValueError on tag mismatch)
    try:
        plaintext = cipher.decrypt_and_verify(ciphertext, tag)
    except ValueError:
        raise ValueError("Decryption failed: authentication tag mismatch — "
                         "data may have been tampered with or passphrase is wrong")

    # Step 7: Return plaintext
    return plaintext
```

---

## 5. Hash Comparison Flow

### Overview

Comparing a user-submitted value against a stored hash must be done in **constant time** to prevent timing-based side-channel attacks. SecureVault uses `hmac.compare_digest` for all hash equality checks.

---

### Input → Process → Output

| Stage | Detail |
|---|---|
| **Input** | `plaintext` (string), `stored_hash` (hex string), `algorithm` (enum) |
| **Process** | Compute fresh hash of `plaintext` → `hmac.compare_digest(computed, stored)` |
| **Output** | `bool` — `True` if equal, `False` otherwise |

### Step-by-Step

1. **Encode plaintext** — convert input string to `UTF-8` bytes.
2. **Compute hash** — hash the input with the same algorithm used to generate `stored_hash`.
3. **Normalize representations** — ensure both the computed hash and stored hash are in the same encoding (both hex strings or both raw bytes).
4. **Constant-time compare** — call `hmac.compare_digest(computed_hash, stored_hash)`:
   - Internally runs XOR across all bytes in both strings.
   - Comparison time is **fixed relative to the length of the strings**, not their content.
   - Returns `True` only if every byte matches.
5. **Return result** — return the boolean; never reveal which byte first differed.

### Security Notes

- **Never use `==`** to compare secrets — Python's `==` short-circuits on the first mismatch, leaking information about how many bytes matched.
- **`hmac.compare_digest`** is implemented in C and explicitly designed to run in constant time regardless of where a mismatch occurs.
- Timing attacks can recover secrets over thousands of network requests by measuring sub-millisecond differences in response time.
- Always compare **hashes of equal, fixed length** — comparing variable-length strings can still leak length information.

### Python Pseudocode

```python
import hmac
import hashlib

def compare_hash(plaintext: str, stored_hash: str, algorithm: str = "sha256") -> bool:
    pw_bytes = plaintext.encode("utf-8")

    # Step 2: Compute fresh hash
    if algorithm == "md5":
        computed = hashlib.md5(pw_bytes).hexdigest()
    elif algorithm == "sha1":
        computed = hashlib.sha1(pw_bytes).hexdigest()
    elif algorithm == "sha256":
        computed = hashlib.sha256(pw_bytes).hexdigest()
    elif algorithm == "sha512":
        computed = hashlib.sha512(pw_bytes).hexdigest()
    else:
        raise ValueError(f"Unsupported algorithm: {algorithm}")

    # Step 3: Normalize (both are hex strings here)
    # Step 4: Constant-time compare
    return hmac.compare_digest(computed, stored_hash)

# Example usage
is_match = compare_hash("my_secret_password", stored_sha256_hex, "sha256")
```

---

## 6. HMAC Generation & Verification Flow

### Overview

HMAC (Hash-based Message Authentication Code) proves both **integrity** (the message has not changed) and **authenticity** (the sender holds the shared secret key). SecureVault uses HMAC-SHA256 for API request signing and data integrity checks.

---

### 6.1 HMAC Generation

#### Input → Process → Output

| Stage | Detail |
|---|---|
| **Input** | `message` (bytes or string), `secret_key` (bytes or string) |
| **Process** | Encode inputs → `HMAC-SHA256(key, message)` → hex-encode |
| **Output** | 64-character hex string (256-bit HMAC) |

#### Step-by-Step

1. **Encode inputs** — convert `message` and `secret_key` to bytes if they are strings (`UTF-8`).
2. **Create HMAC object** — instantiate `hmac.new(key_bytes, digestmod=hashlib.sha256)`.
3. **Feed message** — call `.update(message_bytes)` to process the message.
4. **Finalize digest** — call `.hexdigest()` to produce the 64-character hex HMAC.
5. **Transmit or store** — append the HMAC to the message (e.g., as a header `X-HMAC-SHA256`) or store alongside the data.

#### Security Notes

- The secret key must be **at least 256 bits (32 bytes)** of random data — short keys are vulnerable to brute force.
- HMAC is resistant to **length-extension attacks** (unlike bare SHA-256 of `key || message`).
- Rotate HMAC keys regularly; compromised keys allow undetected forgeries.

#### Python Pseudocode

```python
import hmac
import hashlib

def generate_hmac(message: str | bytes, secret_key: str | bytes) -> str:
    # Step 1: Encode
    if isinstance(message, str):
        message = message.encode("utf-8")
    if isinstance(secret_key, str):
        secret_key = secret_key.encode("utf-8")

    # Steps 2-4: HMAC-SHA256
    mac = hmac.new(key=secret_key, msg=message, digestmod=hashlib.sha256)
    return mac.hexdigest()                         # 64-char hex string
```

---

### 6.2 HMAC Verification

#### Input → Process → Output

| Stage | Detail |
|---|---|
| **Input** | `message` (bytes), `received_hmac` (hex string), `secret_key` (bytes) |
| **Process** | Re-compute HMAC → `hmac.compare_digest(computed, received)` |
| **Output** | `bool` — `True` if authentic and unmodified |

#### Step-by-Step

1. **Re-compute HMAC** — run `generate_hmac(message, secret_key)` to produce a fresh HMAC.
2. **Constant-time compare** — call `hmac.compare_digest(computed_hmac, received_hmac)`.
3. **Accept or reject** — return `True` if match; `False` if forged or tampered.
4. **Log failures** — log HMAC mismatches (without revealing key material) for security monitoring.

#### Security Notes

- **Never use `==`** to compare HMACs — timing attacks apply here too.
- An HMAC mismatch means either the message was tampered with **or** the key is wrong — treat both as a security event.
- A replay attack sends a valid `(message, HMAC)` pair again; defend by including timestamps or nonces inside the message.

#### Python Pseudocode

```python
import hmac

def verify_hmac(message: str | bytes, received_hmac: str,
                secret_key: str | bytes) -> bool:
    # Step 1: Re-compute
    computed_hmac = generate_hmac(message, secret_key)

    # Step 2: Constant-time compare
    is_valid = hmac.compare_digest(computed_hmac, received_hmac)

    # Step 4: Log mismatch
    if not is_valid:
        log_security_event("HMAC verification failed", details={"msg_len": len(message)})

    return is_valid
```

---

## 7. Secure Key Generation Flow

### Overview

SecureVault generates cryptographically secure keys and tokens using the OS CSPRNG (Cryptographically Secure Pseudo-Random Number Generator) via `os.urandom` and Python's `secrets` module. Keys are generated for AES encryption, HMAC signing, session tokens, and API keys.

---

### Input → Process → Output

| Stage | Detail |
|---|---|
| **Input** | `key_type` (enum: `aes256 \| hmac \| session_token \| api_key`), optional `length` override |
| **Process** | Select byte length → `os.urandom(n)` or `secrets.token_bytes(n)` → encode |
| **Output** | Raw bytes, hex string, or URL-safe Base64 string depending on key type |

### Key Length Reference

| Key Type | Byte Length | Bit Strength | Encoding |
|---|---|---|---|
| AES-256 key | 32 B | 256 bits | Raw bytes (or Base64 for storage) |
| AES-128 key | 16 B | 128 bits | Raw bytes |
| HMAC-SHA256 key | 32 B | 256 bits | Raw bytes |
| Session token | 32 B | 256 bits | Hex (64 chars) |
| API key | 32 B | 256 bits | URL-safe Base64 (43 chars) |
| Nonce / IV (GCM) | 12 B | 96 bits | Raw bytes |
| Salt (PBKDF2) | 16 B | 128 bits | Raw bytes |

### Step-by-Step

1. **Determine key length** — select the byte length from the reference table or accept an override.
2. **Source entropy** — call `os.urandom(n)` (delegates to `getrandom()` on Linux, `CryptGenRandom` on Windows, `arc4random` on macOS). These syscalls block until sufficient entropy is available.
3. **Encode for use case**:
   - **Raw bytes** → used directly as AES key input.
   - **Hex** → `raw.hex()` → human-readable session tokens.
   - **URL-safe Base64** → `base64.urlsafe_b64encode(raw).rstrip(b"=").decode()` → compact API keys safe in URLs and headers.
4. **Zeroize after use** — after a key's cryptographic use is complete, overwrite the key bytes in memory (best-effort in Python via `ctypes`).
5. **Never hard-code or log keys** — keys must not appear in source code, configuration files, or log files.

### Security Notes

- `os.urandom` and `secrets` are equivalent in Python 3.6+ and are both backed by the OS CSPRNG — do **not** use `random` module for security-sensitive values.
- Python does not guarantee memory zeroization due to garbage collection and string interning; use `bytearray` (mutable) and overwrite manually for sensitive intermediate values.
- Keys stored at rest must themselves be encrypted (e.g., using a Key Encryption Key derived from a master passphrase or stored in a Hardware Security Module).
- Rotate keys on a schedule: AES keys every 90 days, HMAC signing keys every 30 days, session tokens at every login.

### Python Pseudocode

```python
import os
import secrets
import base64
import ctypes

def generate_key(key_type: str, length: int = None) -> dict:
    lengths = {
        "aes256":        32,
        "aes128":        16,
        "hmac":          32,
        "session_token": 32,
        "api_key":       32,
        "nonce_gcm":     12,
        "salt":          16,
    }

    n = length or lengths.get(key_type)
    if n is None:
        raise ValueError(f"Unknown key type: {key_type}")

    # Step 2: Source entropy from OS CSPRNG
    raw_bytes = os.urandom(n)                      # or secrets.token_bytes(n)

    # Step 3: Encode per use case
    if key_type in ("aes256", "aes128", "hmac", "nonce_gcm", "salt"):
        encoded = base64.b64encode(raw_bytes).decode()   # Base64 for safe storage
        representation = "base64"

    elif key_type == "session_token":
        encoded = raw_bytes.hex()                        # 64-char hex string
        representation = "hex"

    elif key_type == "api_key":
        encoded = base64.urlsafe_b64encode(raw_bytes).rstrip(b"=").decode()
        representation = "urlsafe_base64"

    # Step 4: (Optional) Zeroize raw bytes
    # Use bytearray for mutable keys; overwrite before GC
    mutable = bytearray(raw_bytes)
    ctypes.memset(ctypes.c_char_p(bytes(mutable)), 0, len(mutable))

    return {
        "key_type":       key_type,
        "length_bytes":   n,
        "encoded":        encoded,
        "representation": representation,
    }

# Example: generate AES-256 key
aes_key = generate_key("aes256")

# Example: generate session token
token = generate_key("session_token")["encoded"]   # 64-char hex

# Example: generate API key
api_key = generate_key("api_key")["encoded"]       # 43-char URL-safe Base64
```

---

## Appendix A: Cryptographic Primitives Summary

| Primitive | Algorithm | Standard | SecureVault Use |
|---|---|---|---|
| Symmetric encryption | AES-256-GCM | NIST SP 800-38D | File encryption |
| Key derivation (passphrase) | PBKDF2-HMAC-SHA256 | NIST SP 800-132 | AES key from user passphrase |
| Password hashing | Argon2id | RFC 9106 | User credential storage |
| Password hashing (legacy) | bcrypt | Niels Provos 1999 | Legacy compatibility |
| MAC / message integrity | HMAC-SHA256 | RFC 2104 | API signing, data integrity |
| CSPRNG | OS urandom | FIPS 140-2 compliant | Key / token generation |
| Constant-time compare | hmac.compare_digest | Python stdlib | All secret comparisons |

---

## Appendix B: Common Security Anti-Patterns to Avoid

| Anti-Pattern | Risk | Correct Approach |
|---|---|---|
| `password == stored_hash` | Timing attack | `hmac.compare_digest` |
| AES-ECB mode | Block patterns visible | AES-GCM or AES-CBC with HMAC |
| Reusing nonce/IV | Catastrophic GCM failure | `os.urandom(12)` per encryption |
| Storing plaintext passwords | Credential exposure | Argon2id hash + salt |
| `random.random()` for keys | Predictable keys | `os.urandom()` / `secrets` |
| Hard-coded secret keys | Key exposure in source | Environment variables / KMS |
| Logging sensitive values | Log-based data leak | Scrub secrets before logging |
| Short PBKDF2 iterations | Brute-force risk | ≥ 600,000 iterations (2023+) |

---

*SecureVault Algorithm Workflow Documentation — maintained by the SecureVault security team.*
