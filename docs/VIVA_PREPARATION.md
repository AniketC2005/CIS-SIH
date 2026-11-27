# SecureVault — Viva Preparation (28 Questions & Answers)

## Section A: Message Digests (MD5, SHA-1, SHA-256)

**Q1. What is a cryptographic hash function (message digest)?**
A one-way mathematical function that maps arbitrary-length input data to a fixed-length bit string (digest). Key properties are pre-image resistance, second pre-image resistance, and collision resistance.

**Q2. What are the digest sizes of MD5, SHA-1, and SHA-256?**
- **MD5:** 128 bits (32 hex characters)
- **SHA-1:** 160 bits (40 hex characters)
- **SHA-256:** 256 bits (64 hex characters)

**Q3. Why are MD5 and SHA-1 deprecated for security-critical checks?**
Both have practical collision attacks—two different inputs can be crafted to produce the exact same digest (Wang et al. for MD5; Google's SHAttered attack for SHA-1). SecureVault displays them for educational comparison but uses **SHA-256** for actual file integrity verification.

**Q4. What is the avalanche effect in hashing?**
A tiny change in input (even a single bit) flips roughly 50% of the output bits, making the resulting digest completely unpredictable.

**Q5. Why can't you "decrypt" a SHA-256 hash?**
Hashing is a lossy, many-to-one compression function, not a reversible cipher. It has no decryption key.

---

## Section B: HMAC-SHA256 & Authentication

**Q6. What is HMAC and why is a plain hash insufficient for authentication?**
HMAC (Hash-based Message Authentication Code) combines a cryptographic hash function (`SHA-256`) with a **secret key**. Anyone can recompute a plain `SHA-256(message)` and forge it if they also modify the message, whereas an attacker without the secret key cannot forge a valid HMAC.

**Q7. How is HMAC-SHA256 computed internally?**
$$\text{HMAC}(K, m) = H\big((K' \oplus \text{opad}) \parallel H((K' \oplus \text{ipad}) \parallel m)\big)$$
where $K'$ is the key padded/hashed to block size, `ipad = 0x36`, and `opad = 0x5C`.

**Q8. Why does SecureVault use `hmac.compare_digest()` instead of `==`?**
Standard `==` short-circuits on the first mismatched byte, leaking timing differences (a **timing side-channel attack**). `hmac.compare_digest()` runs in constant time regardless of where a mismatch occurs.

**Q9. What data does SecureVault protect with HMAC-SHA256?**
Canonical JSON metadata (`user_id`, `original_filename`, `stored_filename`, `file_size`, `sha256_hash`, `nonce_b64`, `created_at`) stored in SQLite. If someone alters a filename or hash directly in the database, HMAC verification rejects the file.

**Q10. Why should the HMAC key be separate from the AES encryption key?**
Cryptographic key separation ensures that a compromise or structural interaction in one algorithm never weakens the other. SecureVault loads `VAULT_HMAC_SECRET_KEY` and `VAULT_ENCRYPTION_MASTER_KEY` as distinct 256-bit environment variables.

---

## Section C: AES-256-GCM & Key Management

**Q11. What does AES-256-GCM stand for?**
**Advanced Encryption Standard** with a **256-bit key** operating in **Galois/Counter Mode**.

**Q12. Why did SecureVault choose AES-256-GCM over AES-ECB or AES-CBC?**
- **ECB** leaks patterns in identical plaintext blocks.
- **CBC** only provides confidentiality; without a separate MAC, it is vulnerable to padding-oracle attacks.
- **GCM** is an **AEAD** (Authenticated Encryption with Associated Data) mode that provides both confidentiality (CTR stream) and integrity/authenticity (128-bit GHASH authentication tag) in one pass.

**Q13. What is a nonce in AES-GCM, and why must it never be reused with the same key?**
A **nonce** (Number Used Once, 96 bits / 12 bytes in SecureVault) ensures identical plaintexts encrypt to different ciphertexts. Reusing a `(key, nonce)` pair in GCM breaks confidentiality (XOR of ciphertexts reveals XOR of plaintexts) and allows forgery of the authentication tag.

**Q14. What is Associated Data (AAD) in AES-GCM?**
Data that is authenticated (protected by the GCM tag) but not encrypted. SecureVault binds `user_id:original_filename` as AAD so ciphertext cannot be moved to another user's record.

**Q15. How does SecureVault avoid storing plaintext encryption keys in SQLite?**
It uses **envelope encryption**: each file gets a fresh random 256-bit Data Encryption Key (DEK) via `secrets.token_bytes(32)`, which is then encrypted (wrapped) with the server's `VAULT_ENCRYPTION_MASTER_KEY` (KEK) using AES-256-GCM before saving `wrapped_dek_b64` in SQLite.

**Q16. Why use Python's `secrets` module instead of `random`?**
`random` uses the Mersenne Twister PRNG, which is predictable if internal state is observed. `secrets` wraps the OS Cryptographically Secure PRNG (`/dev/urandom`).

---

## Section D: Authentication, Storage & CIA Triad

**Q17. How does SecureVault implement the CIA Triad?**
- **Confidentiality:** AES-256-GCM encryption + Argon2id password hashing + per-user access control.
- **Integrity:** SHA-256 file digests + AES-GCM 128-bit authentication tag + HMAC-SHA256 metadata verification.
- **Availability:** Authorized users can reliably verify, decrypt, and download their stored files via REST APIs.

**Q18. Why use Argon2id instead of SHA-256 for user passwords?**
SHA-256 is designed to be extremely fast, enabling billions of guesses per second on GPUs. **Argon2id** is deliberately slow and **memory-hard** (64 MiB per hash in SecureVault) with automatic random salting, making brute-force and rainbow-table attacks infeasible.

**Q19. How does logout work with stateless JWTs?**
SecureVault assigns a unique `jti` (JWT ID) to every token and stores revoked `jti` values in the `revoked_tokens` SQLite table on `/api/auth/logout`, immediately invalidating the token.

**Q20. How does SecureVault prevent path traversal attacks?**
It sanitizes uploaded filenames with `werkzeug.utils.secure_filename()`, generates a UUID-prefixed storage name, and verifies with `Path.resolve()` that the final file path stays strictly inside `storage/encrypted/`.

**Q21. Why are all cryptographic operations executed in Python Flask instead of Next.js?**
Keeping cryptography on the backend protects secret keys (`VAULT_ENCRYPTION_MASTER_KEY`, `VAULT_HMAC_SECRET_KEY`) from browser inspection, guarantees consistent verification before releasing files, and enforces server-side audit logging.

**Q22. What happens if an attacker flips 1 byte in an encrypted `.enc` file?**
During verification or download, `AESGCM.decrypt()` checks the 128-bit authentication tag before returning any plaintext, raises `InvalidTag`, logs `AES_GCM_TAG_FAILED`, and returns HTTP `403` without releasing data.

**Q23. What happens if an attacker alters a filename in SQLite?**
The recalculated canonical metadata HMAC will not match `metadata_hmac`. `hmac.compare_digest()` returns `False`, logs `HMAC_VERIFICATION_FAILED`, and rejects the download with HTTP `403`.

**Q24. How does SecureVault prevent User B from downloading User A's file?**
Every `/api/files/<id>/*` route checks `record.user_id == g.current_user.id` (from the verified JWT) and rejects mismatches with HTTP `403`.

**Q25. Walk through the complete SecureVault end-to-end file lifecycle.**
1. User registers/logs in (Argon2id + JWT).
2. User uploads file → filename & extension validated.
3. Backend computes `SHA-256`, `MD5`, and `SHA-1` digests.
4. Backend generates random 256-bit DEK + 96-bit nonce and encrypts with AES-256-GCM.
5. Backend wraps DEK with Master KEK and signs canonical metadata with HMAC-SHA256.
6. Ciphertext saved to `storage/encrypted/`, metadata saved to SQLite.
7. On verify/download: ownership checked → HMAC-SHA256 verified → DEK unwrapped → AES-GCM tag verified & decrypted → SHA-256 recalculated & compared → original file returned.

**Q26. What is the difference between encryption and hashing?**
Encryption is **two-way** (reversible with a key, provides confidentiality); hashing is **one-way** (irreversible, provides integrity verification).

**Q27. What is CORS and why is it configured in `app.py`?**
Cross-Origin Resource Sharing allows the Next.js frontend (`http://localhost:3000`) to call the Flask backend (`http://localhost:5000`) and read custom verification headers (`X-SecureVault-HMAC-Verified`, `X-SecureVault-SHA256-Verified`).

**Q28. What is an ORM and why use SQLAlchemy?**
Object-Relational Mapping maps Python classes (`User`, `FileRecord`) to SQLite tables, using parameterized queries by default to prevent SQL injection.
