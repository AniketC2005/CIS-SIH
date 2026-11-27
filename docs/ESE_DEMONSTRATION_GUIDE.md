# SecureVault — End Semester Exam Demonstration Guide

> **Exam Date:** November 2026 | **Project:** SecureVault — Cryptographic Security Suite  
> **Stack:** Python (Flask) · JavaScript (Vanilla) · Argon2 · AES-256-GCM · HMAC · SQLite

---

## 1. Pre-Demo Checklist

Run through every item below **before** the examiner sits down. Check each box.

### 1.1 Backend
- [ ] Python virtual environment activated (`source venv/bin/activate` or `venv\Scripts\activate` on Windows)
- [ ] All dependencies installed (`pip install -r requirements.txt`)
- [ ] Backend server running on **http://127.0.0.1:5000** (`python app.py` or `flask run`)
- [ ] No red errors in the terminal — only the Flask development-server banner
- [ ] SQLite database file (`securevault.db`) exists in the project root
- [ ] `.env` / config file present with `SECRET_KEY` set

### 1.2 Frontend
- [ ] Frontend files served (open `index.html` in browser **or** a local dev server)
- [ ] Browser console shows **no** CORS or 404 errors
- [ ] All pages load: Register, Login, Dashboard, Hash, Encrypt/Decrypt, HMAC, Key Generator, Activity Log
- [ ] DevTools Network tab shows API calls returning `200 OK`

### 1.3 Test Data Ready
- [ ] At least **one pre-existing user** registered (`testuser` / `Test@1234`)
- [ ] A sample plaintext file ready for encryption demo (e.g., `sample.txt` with the text `"SecureVault Demo — ESE 2026"`)
- [ ] Browser tabs pre-opened: Dashboard, Hash Tool, Encrypt/Decrypt, Activity Log
- [ ] Terminal window positioned alongside browser (split screen for visibility)

### 1.4 Final Sanity Check
```bash
# In terminal — run all at once
curl -s http://127.0.0.1:5000/api/health   # expect {"status":"ok"}
```
- [ ] Health endpoint returns OK
- [ ] Clock is visible (for timing the 10-minute express demo if needed)

---

## 2. Demo Flow Script

Follow the steps in order. The **"Say this"** lines are prompts — speak naturally; don't read verbatim.

---

### Step A — Register a New User → Argon2 Hashing

**What to do:**
1. Navigate to the **Register** page.
2. Fill in: `Username: examdemo` · `Password: Secure@2026` · `Confirm Password: Secure@2026`
3. Click **Register** and show the success response.
4. Open the terminal and show the stored hash in the database:
   ```bash
   sqlite3 securevault.db "SELECT username, password_hash FROM users WHERE username='examdemo';"
   ```

**Say this:**
> "When a user registers, we never store the raw password. Instead, we pass it through **Argon2id** — the winner of the Password Hashing Competition. Notice the hash starts with `$argon2id$` and embeds the **salt**, **time cost**, **memory cost**, and **parallelism** parameters directly in the string. Even if the database leaks, an attacker cannot reverse the hash without spending enormous computational resources."

**Key points to emphasize:**
- Argon2id is resistant to GPU attacks (memory-hard) and side-channel attacks.
- Salt is unique per user — same password ≠ same hash.
- Parameters are stored *with* the hash (self-describing format).

---

### Step B — Login → Session Management

**What to do:**
1. Navigate to the **Login** page.
2. Log in with `examdemo / Secure@2026`.
3. Open **DevTools → Application → Cookies** (or Session Storage) and show the session token.
4. Show the Flask session or JWT token in the network response headers.

**Say this:**
> "On login, the backend verifies the submitted password against the stored Argon2 hash using a **timing-safe comparison** — this prevents timing attacks where an attacker infers a correct guess from response-time differences. On success, Flask creates a **server-side session** with a cryptographically signed cookie using `itsdangerous`. The session ID is random and cannot be forged without the secret key."

**Key points to emphasize:**
- `argon2.verify()` is constant-time.
- Flask's `SECRET_KEY` signs session cookies with HMAC-SHA1 (tamper-proof).
- Session expires on browser close / configurable timeout.

---

### Step C — Dashboard → Analytics and Charts

**What to do:**
1. Navigate to **Dashboard**.
2. Point to the charts — operations performed, hash type distribution, file encryption count.
3. Show the user's activity summary (total hashes, encryptions, keys generated).

**Say this:**
> "The dashboard gives a real-time analytics view of all cryptographic operations this user has performed. Each operation is logged to the SQLite activity table with a timestamp, operation type, and status. The charts are rendered using Chart.js, pulling data from the `/api/stats` endpoint. This demonstrates that security tooling should always have **observability** — you need to know what happened and when."

**Key points to emphasize:**
- Charts show hash algorithm usage breakdown.
- All data is **per-user** — no cross-user data leakage.
- Backend aggregates counts; frontend renders only.

---

### Step D — Hash a Password: MD5 / SHA-1 / SHA-256 / Argon2

**What to do:**
1. Navigate to the **Hash Tool**.
2. Enter input: `"HelloSecureVault2026"`.
3. Select **MD5** → click Hash → show output.
4. Repeat for **SHA-1**, **SHA-256**, and **Argon2id**.
5. Show all four outputs side by side.

**Expected output lengths:**
| Algorithm | Hex Length | Bits |
|-----------|-----------|------|
| MD5       | 32 chars  | 128  |
| SHA-1     | 40 chars  | 160  |
| SHA-256   | 64 chars  | 256  |
| Argon2id  | Full PHC string | — |

**Say this:**
> "Here we can compare all four algorithms on the same input. **MD5 and SHA-1 are broken** — they are fast (designed for file integrity, not passwords) and vulnerable to collision attacks. MD5 collisions can be computed in seconds on a laptop. SHA-256 is a secure general-purpose hash but is also fast — which makes it unsuitable for passwords because an attacker can try billions of guesses per second on a GPU. **Argon2id** is specifically designed to be slow and memory-intensive so that even with specialized hardware, brute-force attacks are impractical."

**Key points to emphasize:**
- MD5/SHA-1: broken for security (collision attacks known).
- SHA-256: secure but fast → not for passwords.
- Argon2id: intentionally slow + memory-hard → ideal for passwords.
- Same input, different algorithms → completely different outputs (avalanche effect).

---

### Step E — Encrypt a File with AES-256-GCM

**What to do:**
1. Navigate to **Encrypt/Decrypt**.
2. Upload `sample.txt` (contents: `"SecureVault Demo — ESE 2026"`).
3. Click **Encrypt**.
4. Show the downloaded/displayed encrypted output (base64-encoded ciphertext + IV + tag).
5. Point out that the original plaintext is completely unreadable.

**Say this:**
> "We use **AES-256-GCM** — Advanced Encryption Standard with a 256-bit key in Galois/Counter Mode. AES is a symmetric cipher — the same key encrypts and decrypts. We chose GCM mode because it provides **authenticated encryption**: it not only encrypts the data but also generates a 128-bit **authentication tag** that detects any tampering. The **IV** (Initialization Vector) is randomly generated for every encryption — reusing an IV with the same key would be catastrophic, so we generate it fresh each time using `os.urandom(12)`."

**Key points to emphasize:**
- 256-bit key = 2²⁵⁶ possible keys — computationally infeasible to brute-force.
- GCM = confidentiality + integrity + authenticity in one operation.
- IV is 12 bytes (96 bits) — always random, never reused.
- Output = `IV || Ciphertext || Auth Tag` (all stored together).

---

### Step F — Decrypt the File → Original Restored

**What to do:**
1. Take the encrypted output from Step E.
2. Click **Decrypt** (using the same key/session key).
3. Show the decrypted output: `"SecureVault Demo — ESE 2026"` — perfectly restored.
4. (Optional bonus) Modify one byte of the ciphertext and attempt decryption → show authentication failure.

**Say this:**
> "Decryption is the reverse: we extract the IV and authentication tag, verify the tag first, then decrypt. If even a single bit of the ciphertext was modified — by an attacker or accidental corruption — the authentication tag check **fails immediately** and decryption is refused. This is the power of authenticated encryption: you get confidentiality and integrity together. The original file is restored byte-for-byte."

**Key points to emphasize:**
- Authentication tag verification happens *before* decryption (fail-fast).
- If tag verification fails → `InvalidTag` exception → operation aborted.
- This prevents padding oracle attacks and chosen-ciphertext attacks.

---

### Step G — Compare Hashes → Timing-Safe Comparison

**What to do:**
1. Navigate to the **Hash Compare** section (or demonstrate inline in hash tool).
2. Enter two hashes — one matching, one not.
3. Show the comparison result.
4. Point to the backend code using `hmac.compare_digest()` or `secrets.compare_digest()`.

**Say this:**
> "A naive hash comparison uses Python's `==` operator, which short-circuits — it stops at the first differing byte. This means comparing a hash that differs in the first byte returns faster than one that differs in the last byte. An attacker measuring these tiny time differences can deduce how many characters match, essentially guessing the hash byte by byte. We use **`hmac.compare_digest()`** which always compares all bytes in constant time, regardless of where the difference lies — no timing information leaks."

**Key points to emphasize:**
- Timing attack: measuring response time to infer secret data.
- `hmac.compare_digest()` = constant-time comparison.
- Used in login (password check), HMAC verification, token comparison.
- Python's `secrets` module provides `secrets.compare_digest()` for the same purpose.

---

### Step H — Generate HMAC → MAC vs Hash

**What to do:**
1. Navigate to **HMAC Generator**.
2. Enter message: `"Transfer $1000 to Account 9876"`.
3. Enter a secret key: `"MySecretHMACKey"`.
4. Select algorithm: **SHA-256**.
5. Click **Generate HMAC** → show the output.
6. Change the message by one character → regenerate → show completely different HMAC.

**Say this:**
> "A cryptographic hash like SHA-256 is a **public function** — anyone can compute it. An HMAC — Hash-based Message Authentication Code — adds a **secret key** to the process. The output is computed as `HMAC = H(key ⊕ opad || H(key ⊕ ipad || message))`. This means only someone who knows the secret key can produce or verify the HMAC. This is used in API authentication, JWT signatures, and verifying that a message hasn't been tampered with in transit. A hash proves integrity; an HMAC proves both **integrity and authenticity**."

**Key points to emphasize:**
- Hash: anyone can compute it → no authentication.
- HMAC: requires secret key → proves origin.
- Change one character → completely different HMAC (avalanche effect).
- Used in JWT (`HS256`), cookies (Flask's signing), API request signing.

---

### Step I — Generate Secure Key → `secrets` Module

**What to do:**
1. Navigate to **Key Generator**.
2. Select key length: **256 bits**.
3. Click **Generate**.
4. Show the hex/base64 output — a fresh random key each time.
5. Click again → show it's completely different.

**Say this:**
> "We use Python's **`secrets`** module — not `random`. The `random` module uses a Mersenne Twister which is a **pseudo-random** number generator seeded from a predictable value. `secrets` pulls from the OS's cryptographically secure random number generator — `/dev/urandom` on Linux/macOS — which gathers entropy from hardware events (keystrokes, disk I/O, network timing). This makes the generated key unpredictable. For a 256-bit key, an attacker would need to guess from 2²⁵⁶ possibilities — there are approximately 10⁷⁷ atoms in the observable universe, so this is computationally infeasible."

**Key points to emphasize:**
- `random` → predictable (not cryptographically secure).
- `secrets` → OS CSPRNG → unpredictable.
- 256-bit key = gold standard for symmetric encryption (AES-256).
- Each click generates a **completely new, independent** key.

---

### Step J — Activity Log → Audit Trail

**What to do:**
1. Navigate to **Activity Log**.
2. Show the log table: timestamp, operation type, status, details.
3. Filter by operation type (e.g., show only "ENCRYPT" events).
4. Point to the entries created during this demo session.

**Say this:**
> "Every operation in SecureVault is logged to an immutable audit trail. This is a core principle of security engineering — **non-repudiation**. If a user claims they never encrypted a file, the log provides evidence. In a production system, this log would be write-once and cryptographically chained (like a blockchain) to prevent tampering. Here we log the operation type, timestamp, user, and status. This also helps with incident response — if a breach occurs, the audit trail shows exactly what was accessed and when."

**Key points to emphasize:**
- Audit trail = non-repudiation + accountability.
- Every hash, encrypt, decrypt, and key generation is recorded.
- Timestamps are UTC (timezone-consistent).
- In production: logs shipped to a SIEM (Security Information and Event Management) system.

---

## 3. Common Examiner Questions & Instant Answers

| Question | Answer |
|----------|--------|
| **Why Argon2 over bcrypt?** | Argon2id is memory-hard (bcrypt is not), making it resistant to GPU/ASIC attacks. Argon2 won the Password Hashing Competition (2015) and is the current OWASP recommendation. bcrypt is still acceptable; Argon2id is simply better. |
| **What is a salt and why is it needed?** | A salt is a random value appended to the password before hashing. It ensures two users with the same password get different hashes, defeating rainbow-table lookups. Each user gets a unique salt. |
| **What is the difference between symmetric and asymmetric encryption?** | Symmetric (AES): same key encrypts and decrypts — fast, used for bulk data. Asymmetric (RSA/ECC): public key encrypts, private key decrypts — slow, used for key exchange and signatures. We use AES-256 (symmetric) because we control both encrypt/decrypt sides. |
| **What is an IV and can it be reused?** | IV (Initialization Vector) randomizes the encryption output so identical plaintexts produce different ciphertexts. In GCM mode, **reusing an IV with the same key is catastrophic** — it completely breaks confidentiality and allows key recovery. We use `os.urandom(12)` to ensure uniqueness. |
| **What is a timing attack?** | An attacker measures how long an operation takes to infer secret information. For example, a string comparison that returns early on first mismatch leaks information. We use `hmac.compare_digest()` which always takes constant time. |
| **Why is MD5 broken?** | MD5 is vulnerable to **collision attacks** — two different inputs that produce the same hash. In 2004, researchers found MD5 collisions computationally. In 2008, a rogue CA certificate was forged using MD5 collisions. It should never be used for security. |
| **What is AES-GCM vs AES-CBC?** | CBC (Cipher Block Chaining) only provides confidentiality — no integrity check. GCM (Galois/Counter Mode) provides **authenticated encryption** — confidentiality + integrity + authenticity. CBC is vulnerable to padding oracle attacks; GCM is not. |
| **What is HMAC used for in practice?** | API request signing (AWS SigV4), JWT tokens (HS256), cookie integrity (Flask sessions), webhook verification (GitHub webhooks), TLS (MAC in older TLS versions). |
| **What is the difference between a hash and a MAC?** | A hash is a public function — anyone can compute it. A MAC (Message Authentication Code) requires a **secret key** — only parties with the key can generate or verify it. HMAC = Hash + Key = Integrity + Authenticity. |
| **What is `secrets` module vs `random`?** | `random` uses Mersenne Twister — deterministic, not cryptographically secure. `secrets` uses the OS CSPRNG (`/dev/urandom`) — non-deterministic, cryptographically secure. Never use `random` for cryptographic purposes. |
| **What is non-repudiation?** | A security property ensuring a party cannot deny having performed an action. The activity log provides evidence of operations. In practice, digital signatures provide cryptographic non-repudiation. |
| **Why store IV with ciphertext?** | The IV is not secret — it only needs to be unique. Storing it with the ciphertext allows decryption without a separate channel. The key remains secret; the IV does not need to be. |
| **What is the avalanche effect?** | A property of good hash/cipher functions: changing even one bit of input changes approximately 50% of the output bits unpredictably. We demonstrate this by changing one character in the HMAC input and showing a completely different output. |
| **Is SQLite secure for production?** | SQLite is fine for a demo/prototype. Production would use PostgreSQL/MySQL with encrypted connections (TLS), row-level security, and secrets management (HashiCorp Vault / AWS Secrets Manager). Passwords are always hashed regardless of DB choice. |

---

## 4. Code Walkthrough Order

Show files in this sequence — from foundations to features:

```
1. requirements.txt          → Dependencies: Flask, argon2-cffi, PyCryptodome, etc.
2. app.py (or __init__.py)   → Flask app setup, SECRET_KEY, session config
3. models.py                 → User model: username + password_hash fields (never plaintext)
4. auth.py                   → register(): Argon2 hashing; login(): verify + session creation
5. crypto/hashing.py         → MD5, SHA-1, SHA-256, Argon2 implementations
6. crypto/encryption.py      → AES-256-GCM: encrypt() and decrypt() with IV generation
7. crypto/hmac_gen.py        → HMAC-SHA256 generation and verification
8. crypto/keygen.py          → secrets.token_bytes() / secrets.token_hex()
9. routes/api.py             → REST endpoints (show timing-safe compare here too)
10. models/activity_log.py   → Audit log model: log_activity() function
11. static/js/main.js        → Frontend API calls, Chart.js integration
12. static/js/charts.js      → Dashboard analytics rendering
```

> [!TIP] Open files side-by-side: show the **frontend call** on the left and the **backend handler** on the right to demonstrate the full request-response cycle.

---

## 5. Troubleshooting: When Things Go Wrong

### Backend Won't Start
```bash
# Check port conflict
lsof -i :5000
kill -9 <PID>          # kill whatever is using port 5000
python app.py          # restart
```
**Say:** "Port 5000 was in use — common on macOS where AirPlay uses it. We just freed the port and restarted."

### CORS Error in Browser Console
- Ensure `flask-cors` is installed and `CORS(app)` is called in `app.py`.
- Quick fix: open `index.html` via the Flask server (`http://127.0.0.1:5000`) not as a `file://` URL.

### Database Error / Missing Table
```bash
python -c "from app import db; db.create_all()"
# or
flask shell
>>> from app import db; db.create_all()
```
**Say:** "The database wasn't initialized. We ran `db.create_all()` to create all tables from our SQLAlchemy models."

### Argon2 `VerifyMismatchError`
- This means the password is genuinely wrong — not a bug.
- If during demo: use the pre-registered test user (`testuser / Test@1234`).

### Encryption Fails (`ValueError: MAC check failed`)
- The ciphertext was corrupted or the wrong key was used.
- **During demo:** re-encrypt and immediately decrypt in the same session.
- **Say:** "This is actually the system working correctly — it detected data tampering and refused to decrypt. This is the GCM authentication tag doing its job."

### Frontend Shows Blank / No Data
```bash
# Check browser console for errors
# Hard refresh: Ctrl+Shift+R (Windows) / Cmd+Shift+R (Mac)
# Check API base URL in js config file
```

### Session Keeps Expiring
- Set `SESSION_PERMANENT = True` and `PERMANENT_SESSION_LIFETIME = timedelta(hours=2)` in app config.
- Or: keep the demo browser tab active (don't switch tabs during the demo).

### Slow Response on Argon2
- Expected — Argon2 is **intentionally slow**.
- **Say:** "The slight delay you see is Argon2 deliberately taking ~0.5–1 second. That's the whole point — it makes brute-forcing 1000x harder."

---

## 6. Ten-Minute Express Demo Checklist

> [!IMPORTANT] Use this if the examiner says "show me the highlights" or time is limited.

| # | Action | Time | What to say |
|---|--------|------|-------------|
| 1 | Register user → show DB hash | 1 min | "Argon2id — memory-hard, salted, never plaintext" |
| 2 | Login → show session cookie | 1 min | "Timing-safe verify, signed session token" |
| 3 | Hash same input: MD5 vs SHA-256 vs Argon2 | 2 min | "Broken → Secure → Password-safe. Speed vs safety tradeoff" |
| 4 | Encrypt file → show ciphertext | 1.5 min | "AES-256-GCM: symmetric, authenticated, random IV" |
| 5 | Decrypt → show original | 0.5 min | "Tag verified first, then decrypted — integrity guaranteed" |
| 6 | Generate HMAC → change message → show different output | 1 min | "Key + Hash = Authenticity. Avalanche effect." |
| 7 | Generate secure key | 0.5 min | "`secrets` module — OS CSPRNG, not predictable `random`" |
| 8 | Activity log | 0.5 min | "Audit trail — non-repudiation, every operation logged" |

**Total: ~8 minutes** — leaves 2 minutes for questions.

---

## Quick Reference Card

```
Backend:   python app.py          → http://127.0.0.1:5000
Frontend:  http://127.0.0.1:5000  (or open index.html)
Test user: testuser / Test@1234
DB:        sqlite3 securevault.db

Key algorithms used:
  Passwords  → Argon2id  (argon2-cffi)
  Encryption → AES-256-GCM  (PyCryptodome)
  Integrity  → HMAC-SHA256  (hmac module)
  Keys       → secrets.token_bytes(32)  (secrets module)
  Compare    → hmac.compare_digest()  (constant-time)
```

---

*SecureVault · End Semester Exam 2026 · Demonstration Guide*  
*Generated: November 26, 2026*
