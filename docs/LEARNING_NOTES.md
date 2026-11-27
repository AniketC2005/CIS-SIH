# 📓 SecureVault — Personal Learning Notes

> *"Cryptography is not about keeping secrets from your enemies — it's about keeping secrets from your future self who forgot the password."*

---

## Table of Contents

1. [What I Learned Building SecureVault](#1-what-i-learned-building-securevault)
2. [Key Cryptography Concepts — Simply Explained](#2-key-cryptography-concepts--simply-explained)
3. [Mistakes to Avoid in Cryptographic Implementations](#3-mistakes-to-avoid-in-cryptographic-implementations)
4. [Why Real-World Crypto Avoids Custom Implementations](#4-why-real-world-crypto-avoids-custom-implementations)
5. [Important Python Libraries and What They Do](#5-important-python-libraries-and-what-they-do)
6. [Security Best Practices Learned](#6-security-best-practices-learned)
7. [Resources for Further Learning](#7-resources-for-further-learning)
8. [Glossary of Terms](#8-glossary-of-terms)

---

## 1. What I Learned Building SecureVault

Building SecureVault was a hands-on journey into applied cryptography and secure software design. Here are the most important takeaways from the project:

### 🔐 Security is a System, Not a Feature
Security cannot be bolted on after the fact. Every design decision — from how passwords are stored, to how files are named, to how errors are reported — has security implications. I learned to think about threat models before writing a single line of code.

### 🧱 Layers of Protection Matter
SecureVault uses multiple layers:
- **Password hashing** (Argon2) for user authentication
- **Symmetric encryption** (AES-GCM) for protecting vault data
- **HMAC integrity checks** to detect tampering
- **Secure key derivation** (PBKDF2 / Argon2) to convert passwords into cryptographic keys

Each layer independently reduces the attack surface. If one fails, another still provides protection.

### 🛑 Cryptography Is Easy to Get Wrong
I learned that most real-world breaches don't exploit mathematical weaknesses in algorithms — they exploit *implementation mistakes*: reusing nonces, truncating hashes, using weak random number generators, or skipping integrity checks entirely.

### 🔑 Key Management Is the Hardest Part
Choosing *AES-256-GCM* was straightforward. Deciding *where the key lives*, *how long it lives*, and *who can access it* was the genuinely hard problem. Keys stored insecurely are worse than no encryption at all.

### ⏱️ Performance vs. Security Trade-Offs
Argon2 is intentionally slow — that's not a bug, it's the feature. I learned to appreciate that spending 300ms on a password hash is a reasonable trade-off that makes brute-force attacks millions of times harder for an attacker.

### 📐 Primitives vs. Protocols
Cryptographic *primitives* (SHA-256, AES, RSA) are building blocks. *Protocols* (TLS, SSH, JWT) combine them correctly. I learned never to combine primitives myself without following an established, peer-reviewed protocol — the interactions between primitives can introduce vulnerabilities the primitives don't have individually.

---

## 2. Key Cryptography Concepts — Simply Explained

### 🔎 Hash Functions — The Fingerprint Analogy

> **Analogy:** A fingerprint uniquely identifies a person, but you cannot reconstruct the person from the fingerprint.

A **hash function** takes any input (a password, a file, a message) and produces a fixed-size output called a *digest* or *hash*. The key properties are:

| Property | What It Means |
|---|---|
| **Deterministic** | Same input always gives the same hash |
| **One-way** | You cannot reverse the hash to get the original input |
| **Avalanche effect** | Changing even one character completely changes the hash |
| **Collision resistant** | It is computationally infeasible to find two inputs with the same hash |

**In SecureVault:** SHA-256 hashes are used to verify file integrity. If someone tampers with a stored file, the hash will no longer match, and the tampering is detected instantly.

```
Input:  "hello"       → SHA-256 → 2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824
Input:  "hello!"      → SHA-256 → ce06092fb948d9af3abf6a4c8f2fdefa39f0de5b481d60d6fbb9e3d8e1
                                   (completely different — avalanche effect)
```

**Common hash algorithms:**
- `MD5` — ❌ Broken, never use for security
- `SHA-1` — ❌ Deprecated, collision attacks exist
- `SHA-256` / `SHA-3` — ✅ Current standard, safe to use
- `bcrypt` / `Argon2` — ✅ Purpose-built for *password* hashing (see below)

---

### 🔒 Symmetric Encryption — The Locked Box Analogy

> **Analogy:** You put a secret letter in a lockbox, lock it with a key, and give it to a courier. Only someone with a copy of that same key can open the box and read the letter.

**Symmetric encryption** uses the *same key* to both encrypt and decrypt data. The key is the shared secret between sender and receiver.

```
Plaintext  + Key  →  [Encrypt]  →  Ciphertext
Ciphertext + Key  →  [Decrypt]  →  Plaintext
```

**How AES-256-GCM works in SecureVault:**

1. A 256-bit (32-byte) key is derived from the user's master password
2. A random 12-byte **nonce** (Number Used Once) is generated for each encryption operation
3. The plaintext is encrypted using AES in GCM mode
4. GCM also produces an **authentication tag** — a built-in integrity check
5. The nonce + ciphertext + tag are stored together

```
[Nonce (12 bytes)] [Ciphertext (variable)] [Auth Tag (16 bytes)]
```

> **Why GCM mode?** GCM (Galois/Counter Mode) provides both *confidentiality* (you can't read it) and *authenticity* (you can tell if it was tampered with) in a single pass — it is an **AEAD** (Authenticated Encryption with Associated Data) cipher.

**Key concepts:**
- **Key** — the secret; must be truly random and kept confidential
- **Nonce / IV** — must be unique per encryption but does not need to be secret
- **Ciphertext** — the scrambled output; meaningless without the key
- **Authentication tag** — proves the ciphertext hasn't been modified

---

### ✉️ HMAC — The Signed Letter Analogy

> **Analogy:** You write a letter, then seal it with wax using your personal signet ring. The receiver can verify the seal is yours and that nobody opened and re-sealed the letter during transit.

**HMAC (Hash-based Message Authentication Code)** combines a hash function with a secret key to produce a tag that proves:
1. The message came from someone who knows the key (**authenticity**)
2. The message was not modified in transit (**integrity**)

```
HMAC(key, message) = Hash(key ⊕ opad || Hash(key ⊕ ipad || message))
```

You don't need to memorize that formula — the important part is:
- Without the key, an attacker cannot forge a valid HMAC
- Even a single byte change to the message produces a completely different HMAC
- HMAC is *not* encryption — the message is still readable; it only proves authenticity

**In SecureVault:** HMAC-SHA256 is used to sign vault metadata and configuration files. Before loading any stored data, the HMAC is verified — if it doesn't match, the data is rejected as tampered.

> **HMAC vs. a plain hash:** A plain `SHA256(message)` can be recomputed by an attacker who modifies the message. `HMAC(key, message)` cannot be forged without knowing the key.

---

### 🏦 Argon2 — The Slow Safe Analogy

> **Analogy:** A regular hash is like a cheap bicycle lock — fast to open and cheap to attack. Argon2 is like a bank vault — it deliberately takes time, requires heavy machinery, and is expensive to brute-force.

**Argon2** is a *password hashing function* (not a general-purpose hash). It won the Password Hashing Competition in 2015 and is the current recommended standard. Its key feature is that it is *intentionally slow and memory-hard*.

**Why slow is good:**
- Checking your own password: 300ms → barely noticeable
- Attacker testing 1 billion passwords: 300ms × 1,000,000,000 = **9.5 years** on a single machine

**Three variants:**

| Variant | Best For |
|---|---|
| `Argon2d` | Resistance to GPU attacks (cryptocurrency contexts) |
| `Argon2i` | Resistance to side-channel attacks |
| `Argon2id` | ✅ **Recommended** — hybrid of d and i; best for password hashing |

**Argon2 parameters (tunable difficulty):**

```python
# In SecureVault — example Argon2 parameters
time_cost    = 3        # number of iterations
memory_cost  = 65536    # 64 MB of RAM required
parallelism  = 2        # threads to use
hash_length  = 32       # output key length in bytes
salt         = os.urandom(16)  # unique random salt per password
```

**The salt:** A random value mixed into the hash so that two users with the same password produce completely different hashes. This defeats *rainbow table* attacks.

```
Argon2id("password123", salt_A) → 9f3a...c1b2  (Alice's hash)
Argon2id("password123", salt_B) → 44de...88af  (Bob's hash — completely different!)
```

---

## 3. Mistakes to Avoid in Cryptographic Implementations

These are real mistakes that have caused real-world security breaches:

### ❌ Reusing Nonces / IVs
In AES-GCM, reusing a nonce with the same key is **catastrophic**. An attacker can XOR two ciphertexts encrypted under the same nonce to recover information about the plaintexts — and in GCM specifically, can also recover the authentication key, completely breaking integrity.

**Fix:** Always generate a fresh cryptographically random nonce for every encryption operation.
```python
nonce = os.urandom(12)  # ✅ Always fresh
```

### ❌ Using `random` Instead of `os.urandom` / `secrets`
Python's `random` module is a *pseudorandom* number generator seeded from a predictable source. It is **not** cryptographically secure.

```python
# ❌ WRONG — predictable
import random
key = bytes([random.randint(0, 255) for _ in range(32)])

# ✅ CORRECT — cryptographically secure
import os
key = os.urandom(32)
```

### ❌ Rolling Your Own Crypto
Implementing your own AES, your own hash function, or your own protocol is almost always wrong. Even expert cryptographers don't do this in production. Use vetted libraries.

### ❌ Using MD5 or SHA-1 for Security
MD5 and SHA-1 are broken — collision attacks are practical. Never use them for password hashing, digital signatures, or integrity verification. Use SHA-256 or SHA-3.

### ❌ Storing Passwords in Plain Text or With Reversible Encryption
Passwords should be hashed, never encrypted. Encryption implies you can decrypt — meaning if your key is compromised, all passwords are exposed. A hash cannot be reversed.

```python
# ❌ WRONG
db.store("password", encrypt(user_password, app_key))

# ✅ CORRECT
db.store("password_hash", argon2.hash(user_password))
```

### ❌ Not Validating Ciphertext Before Decrypting
Always verify HMAC or authentication tags *before* attempting decryption. Processing malformed ciphertext can leak timing information through *padding oracle attacks*.

### ❌ Hardcoding Keys or Secrets in Source Code
Keys in source code end up in version control history, logs, and error messages.

```python
# ❌ WRONG
SECRET_KEY = "my-super-secret-key-12345"

# ✅ CORRECT
SECRET_KEY = os.environ.get("SECRET_KEY") or load_from_keychain()
```

### ❌ Timing-Sensitive Comparisons With `==`
Python's `==` operator short-circuits on the first differing byte, leaking timing information that can be exploited.

```python
# ❌ WRONG — timing leak
if stored_hmac == computed_hmac:

# ✅ CORRECT — constant-time comparison
import hmac
if hmac.compare_digest(stored_hmac, computed_hmac):
```

### ❌ Ignoring Error Messages That Leak Information
Error messages like `"Wrong password"` vs `"User not found"` let attackers enumerate valid usernames. Return generic errors like `"Invalid credentials"`.

---

## 4. Why Real-World Crypto Avoids Custom Implementations

### The Expert Problem
Cryptography algorithms are designed by mathematicians with decades of specialized training. Even if you implement AES exactly according to the spec, you will likely be vulnerable to *side-channel attacks* — information leaks through timing, power consumption, or cache behavior — that the algorithm designers already knew how to prevent.

### The Review Problem
Production cryptographic libraries like OpenSSL, libsodium, and Python's `cryptography` package have been:
- Reviewed by hundreds of expert cryptographers
- Audited by security firms
- Tested against millions of edge cases
- Battle-tested across billions of real-world deployments

Your implementation has been reviewed by: you.

### The Maintenance Problem
Cryptography breaks over time. SHA-1 was considered safe in 2000; it was broken by 2017. When an algorithm is deprecated, library maintainers push patches. If you rolled your own, *you* are the maintainer.

### The Interoperability Problem
Real systems need to communicate with other systems. Standard implementations follow RFCs and can interoperate with every other compliant implementation. Custom implementations can't.

### The Principle of Least Astonishment
When you use `from cryptography.hazmat.primitives.ciphers.aead import AESGCM`, any engineer reading your code immediately understands what cryptographic guarantee you're providing. Custom implementations require a full security review every time someone reads the code.

> **Bottom line:** Cryptography is one of the few fields where "standing on the shoulders of giants" is not just advisable — it is mandatory. Use well-tested libraries. Trust the math, not the implementation.

---

## 5. Important Python Libraries and What They Do

### `cryptography` (PyCA)
**Package:** `pip install cryptography`  
**What it does:** The gold standard Python cryptography library. Provides high-level recipes and low-level hazmat (Hazardous Materials) primitives.

```python
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives import hashes, hmac
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
```

| Module | Purpose |
|---|---|
| `ciphers.aead.AESGCM` | AES-256-GCM authenticated encryption |
| `hashes.SHA256` | SHA-256 hashing |
| `hmac.HMAC` | HMAC message authentication |
| `kdf.pbkdf2.PBKDF2HMAC` | Password-based key derivation |
| `kdf.scrypt.Scrypt` | Memory-hard key derivation (alternative to Argon2) |

---

### `argon2-cffi`
**Package:** `pip install argon2-cffi`  
**What it does:** Python bindings for the Argon2 reference implementation. Provides simple, safe password hashing.

```python
from argon2 import PasswordHasher

ph = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2)
hash = ph.hash("my_password")        # Hash a password
ph.verify(hash, "my_password")       # Verify (raises exception on failure)
ph.check_needs_rehash(hash)          # Check if parameters need upgrading
```

---

### `secrets`
**Package:** Built-in (Python 3.6+)  
**What it does:** Cryptographically secure random number generation for tokens, keys, and nonces.

```python
import secrets

token = secrets.token_hex(32)        # 64-char hex string (256 bits)
token = secrets.token_urlsafe(32)    # URL-safe base64 string
key = secrets.token_bytes(32)        # 32 raw random bytes
```

---

### `hashlib`
**Package:** Built-in  
**What it does:** Standard library hashing using SHA-2 family, BLAKE2, and others.

```python
import hashlib

digest = hashlib.sha256(b"data").hexdigest()
digest = hashlib.sha3_256(b"data").digest()
digest = hashlib.blake2b(b"data", digest_size=32).digest()
```

---

### `hmac`
**Package:** Built-in  
**What it does:** Standard library HMAC implementation with constant-time comparison.

```python
import hmac, hashlib

mac = hmac.new(key, message, hashlib.sha256).digest()
hmac.compare_digest(mac1, mac2)   # Constant-time comparison
```

---

### `os`
**Package:** Built-in  
**What it does:** Provides `os.urandom()` — the OS's cryptographically secure random bytes source.

```python
import os

nonce = os.urandom(12)   # 96-bit nonce for AES-GCM
salt  = os.urandom(16)   # 128-bit salt for Argon2
key   = os.urandom(32)   # 256-bit random key
```

---

### `base64`
**Package:** Built-in  
**What it does:** Encodes binary data (keys, hashes, ciphertext) into ASCII-safe strings for storage and transmission.

```python
import base64

encoded = base64.b64encode(binary_data).decode()
decoded = base64.b64decode(encoded_string)
url_safe = base64.urlsafe_b64encode(binary_data)
```

---

## 6. Security Best Practices Learned

### 🔑 Key Derivation, Not Direct Password Use
Never use a user password directly as an encryption key. Passwords are short, predictable, and low-entropy. Always derive a key using a KDF (Key Derivation Function):

```
password → Argon2id(password, salt, params) → 256-bit key → AES-256-GCM
```

### 🎲 Always Use Cryptographically Secure Random Sources
Every random value in a cryptographic context — nonces, salts, tokens, keys — must come from `os.urandom()` or `secrets`, never from `random`.

### 🏷️ Authenticate Everything You Encrypt
"Encrypt-then-MAC" or use an AEAD cipher like AES-GCM. Never store or transmit ciphertext without an integrity check. Unauthenticated ciphertext is vulnerable to bit-flipping and padding oracle attacks.

### 🧂 Unique Salt Per Password
Every stored password hash must have its own unique, randomly generated salt. This ensures two identical passwords produce different hashes, defeating rainbow tables and batch cracking.

### 🗂️ Separate Keys for Separate Purposes
Don't use the same key for encryption and for HMAC. Derive separate sub-keys from a master key:

```python
# Derive two sub-keys from one master key
encryption_key = KDF(master_key, context="encryption")
mac_key        = KDF(master_key, context="authentication")
```

### ⏱️ Constant-Time Comparisons
Any comparison involving a secret value (HMAC, password hash, token) must use `hmac.compare_digest()` to prevent timing attacks.

### 🗑️ Zeroise Sensitive Data
In Python, it's difficult to truly zero memory (the garbage collector controls this), but do your best to delete references to sensitive values when done:

```python
del password
del key
```

### 🔒 Principle of Least Privilege
Cryptographic keys should have the minimum scope and lifetime needed. A session key should expire with the session. A file encryption key should be scoped to that file.

### 📋 Explicit Error Handling Without Information Leakage
Return generic error messages to users. Log detailed errors server-side only. Never let error messages differentiate between "wrong username" and "wrong password."

### 🔄 Plan for Algorithm Agility
Design your storage format to include algorithm identifiers so you can migrate to stronger algorithms in the future without breaking existing data:

```json
{
  "algorithm": "AES-256-GCM",
  "kdf": "argon2id",
  "kdf_params": { "time_cost": 3, "memory_cost": 65536 },
  "nonce": "...",
  "ciphertext": "...",
  "tag": "..."
}
```

---

## 7. Resources for Further Learning

### 📚 Books

| Title | Author | Why Read It |
|---|---|---|
| *Cryptography Engineering* | Ferguson, Schneier, Kohno | Practical, opinionated guide to building secure systems — excellent starting point |
| *The Code Book* | Simon Singh | Engaging history of cryptography from Caesar ciphers to RSA — builds intuition |
| *Applied Cryptography* | Bruce Schneier | Comprehensive reference covering algorithms and protocols in depth |
| *Real-World Cryptography* | David Wong | Modern, practical guide focused on tools cryptographers actually use today |
| *Security Engineering* | Ross Anderson | Broad coverage of the security engineering discipline beyond just crypto |

---

### 🎓 Online Courses

| Course | Platform | Level |
|---|---|---|
| [Cryptography I](https://www.coursera.org/learn/crypto) — Dan Boneh | Coursera (Stanford) | Intermediate — rigorous mathematical treatment |
| [Cryptography II](https://www.coursera.org/learn/crypto2) — Dan Boneh | Coursera (Stanford) | Advanced — protocols and constructions |
| [Practical Cryptography for Developers](https://cryptobook.nakov.com/) | Free e-book | Beginner/Intermediate — code-first approach |
| [CS 161: Computer Security](https://cs161.org/) | UC Berkeley (free) | Intermediate — covers crypto, web security, and system security |

---

### 🌐 Online References

| Resource | URL | Purpose |
|---|---|---|
| CryptoPals Challenges | https://cryptopals.com | Hands-on crypto attack challenges — the best way to learn what can go wrong |
| OWASP Cryptographic Storage Cheat Sheet | https://cheatsheetseries.owasp.org/cheatsheets/Cryptographic_Storage_Cheat_Sheet.html | Authoritative best practices reference |
| NIST Cryptographic Standards | https://csrc.nist.gov/publications | Official US government algorithm recommendations |
| PyCA Cryptography Docs | https://cryptography.io/en/latest/ | Documentation for the Python `cryptography` library |
| Argon2 Reference | https://github.com/P-H-C/phc-winner-argon2 | The official Argon2 specification and implementation |
| Latacora Blog | https://latacora.micro.blog/2018/04/03/cryptographic-right-answers.html | "Cryptographic Right Answers" — quick reference for algorithm choices |

---

### 🎙️ Podcasts & Talks

- **Security Now** (podcast) — Steve Gibson & Leo Laporte — weekly deep dives into security topics
- **Risky Business** (podcast) — infosec news and interviews
- **"How the NSA Attacks Tor/Firefox Users"** — Jacob Appelbaum, 30c3 (YouTube)
- **"Cryptography: The Whole Nine Yards"** — Dan Boneh, Stanford (YouTube)

---

## 8. Glossary of Terms

| Term | Definition |
|---|---|
| **AES** | Advanced Encryption Standard. A symmetric block cipher standardised by NIST in 2001. Used in SecureVault as AES-256-GCM. |
| **AEAD** | Authenticated Encryption with Associated Data. A cipher mode that provides both confidentiality and integrity. AES-GCM is an AEAD scheme. |
| **Argon2** | A memory-hard password hashing function. Winner of the 2015 Password Hashing Competition. Recommended for all new password storage. |
| **Authentication Tag** | A short value appended to ciphertext in AEAD schemes (e.g., GCM). Verifying the tag confirms the ciphertext has not been tampered with. |
| **Avalanche Effect** | The property of a hash function whereby a tiny change in input produces a completely different output. |
| **Block Cipher** | An encryption algorithm that operates on fixed-size blocks of data (e.g., AES operates on 128-bit blocks). |
| **Brute Force Attack** | Attempting every possible password or key until the correct one is found. Memory-hard KDFs make this computationally expensive. |
| **Ciphertext** | The encrypted (scrambled) output of an encryption algorithm. Meaningless without the decryption key. |
| **Collision** | When two different inputs produce the same hash output. Secure hash functions are designed to make collisions computationally infeasible. |
| **CTR Mode** | Counter Mode. A block cipher mode that turns AES into a stream cipher. Does not provide integrity on its own (unlike GCM). |
| **Decryption** | The process of converting ciphertext back into plaintext using the correct key. |
| **Digest** | Another word for a hash output. The fixed-size fingerprint produced by a hash function. |
| **Encryption** | The process of converting plaintext into ciphertext using a key. |
| **Entropy** | A measure of randomness or unpredictability. High-entropy values (from `os.urandom`) are essential for keys, nonces, and salts. |
| **GCM** | Galois/Counter Mode. A mode of operation for block ciphers that provides authenticated encryption. The recommended mode for AES. |
| **Hash Function** | A function that maps input data of arbitrary size to a fixed-size output (digest). One-way and deterministic. |
| **HMAC** | Hash-based Message Authentication Code. Combines a hash function with a secret key to produce an authentication tag that proves message authenticity and integrity. |
| **IV** | Initialization Vector. See *Nonce*. Sometimes used interchangeably, though technically they differ in context. |
| **KDF** | Key Derivation Function. Derives one or more cryptographic keys from a secret value (such as a password). Examples: PBKDF2, Argon2, HKDF. |
| **Key** | A secret value used as input to an encryption or authentication algorithm. Must be kept confidential and generated with high entropy. |
| **Key Stretching** | The process of using a KDF to make a low-entropy password into a high-entropy key, while increasing computational cost to slow brute-force attacks. |
| **MAC** | Message Authentication Code. A short value computed from a message and a secret key, used to verify authenticity and integrity. HMAC is a type of MAC. |
| **Master Password** | The single password a user remembers, from which all vault keys are derived. Never stored directly — only its hash is stored. |
| **Memory-Hard** | A property of algorithms (like Argon2) that require large amounts of RAM to compute, making them expensive to parallelise on GPUs or ASICs. |
| **Nonce** | Number Used Once. A random or counter value used to ensure each encryption operation is unique. In AES-GCM, the nonce is 12 bytes. Must never be reused with the same key. |
| **One-Way Function** | A function that is easy to compute in one direction but computationally infeasible to reverse. Hash functions are one-way functions. |
| **Padding Oracle Attack** | An attack that exploits error messages from a system that leaks whether decrypted padding is valid, allowing an attacker to decrypt ciphertext without the key. AEAD ciphers are immune. |
| **PBKDF2** | Password-Based Key Derivation Function 2. A KDF that applies a hash function many times with a salt. Less memory-hard than Argon2 but widely supported. |
| **Plaintext** | The original, unencrypted data before encryption is applied. |
| **Rainbow Table** | A precomputed table of password-to-hash mappings used to reverse hashes. Salting defeats rainbow table attacks. |
| **Salt** | A random value added to a password before hashing to ensure unique hashes even for identical passwords. Stored alongside the hash. |
| **Scrypt** | A memory-hard KDF by Colin Percival. An alternative to Argon2 with similar memory-hardness properties. |
| **SHA-256** | Secure Hash Algorithm 256-bit. Part of the SHA-2 family. Currently secure and recommended for general-purpose hashing. |
| **Side-Channel Attack** | An attack that exploits information leaked by the physical implementation of a system (timing, power consumption, electromagnetic radiation) rather than weaknesses in the algorithm itself. |
| **Symmetric Encryption** | Encryption where the same key is used to both encrypt and decrypt. Fast and efficient. AES is a symmetric cipher. |
| **Timing Attack** | A side-channel attack where an attacker measures how long operations take to infer secret information (e.g., comparing strings byte-by-byte leaks which bytes match). |
| **Vault** | In SecureVault: the encrypted storage container holding user secrets, credentials, or files. |

---

*Last updated: November 2026 · SecureVault Project*
