# SecureVault — Testing Guide

> **Last updated:** 2026-11-26  
> **Project layout:** `backend/` (Python / Flask) · `frontend/` (Next.js / TypeScript)

---

## Table of Contents

1. [Testing Strategy Overview](#1-testing-strategy-overview)
2. [Backend Unit Tests (pytest)](#2-backend-unit-tests-pytest)
   - [2.1 Hash Functions](#21-hash-functions-md5--sha-1--sha-256)
   - [2.2 Password Hashing](#22-password-hashing-argon2--bcrypt)
   - [2.3 AES-256-GCM Encryption / Decryption](#23-aes-256-gcm-encryptiondecryption)
   - [2.4 HMAC Generation & Verification](#24-hmac-generation--verification)
   - [2.5 API Endpoint Tests (Flask Test Client)](#25-api-endpoint-tests-flask-test-client)
3. [Frontend Testing](#3-frontend-testing)
   - [3.1 Component Testing](#31-component-testing)
   - [3.2 API Integration Testing](#32-api-integration-testing)
4. [Manual Testing Checklist](#4-manual-testing-checklist)
5. [Test Data Examples](#5-test-data-examples)
6. [Sample pytest Code](#6-sample-pytest-code)
7. [How to Run Tests](#7-how-to-run-tests)
8. [Expected Test Results](#8-expected-test-results)

---

## 1. Testing Strategy Overview

SecureVault follows a **three-tier testing pyramid**:

```
         ┌──────────────┐
         │   Manual /   │  ← exploratory, checklist-driven
         │  E2E Tests   │
         ├──────────────┤
         │  Integration │  ← Flask test client, fetch mocks
         │    Tests     │
         ├──────────────┤
         │  Unit Tests  │  ← crypto primitives, utilities
         └──────────────┘
```

| Layer | Tooling | Coverage Target |
|---|---|---|
| Unit | `pytest` + `pytest-cov` | ≥ 90 % of `backend/modules/` |
| Integration | Flask test client · `jest` + `msw` | All API routes |
| Component | `jest` + `@testing-library/react` | All UI components |
| Manual / E2E | Checklist below | Critical user flows |

### Guiding Principles

- **Determinism first** — crypto tests use fixed keys/IVs for reproducibility; randomness is mocked where needed.
- **Negative-path coverage** — every happy-path test has at least one failure-mode counterpart (wrong key, tampered ciphertext, bad HMAC, etc.).
- **No secrets in source** — test keys/passwords are synthetic, clearly labelled, and never reused in production.
- **CI gating** — all unit and integration tests must pass before merging to `main`.

---

## 2. Backend Unit Tests (pytest)

### Project Layout for Tests

```
backend/
├── modules/
│   ├── hashing.py          # MD5, SHA-1, SHA-256 helpers
│   ├── password_hashing.py # Argon2, bcrypt wrappers
│   ├── encryption.py       # AES-256-GCM
│   └── hmac_utils.py       # HMAC-SHA256 helpers
├── routes/
│   └── ...                 # Flask blueprints
tests/
├── conftest.py
├── test_hash_functions.py
├── test_password_hashing.py
├── test_encryption.py
├── test_hmac.py
└── test_api_endpoints.py
```

### 2.1 Hash Functions (MD5 · SHA-1 · SHA-256)

#### What is tested

| Test case | Description |
|---|---|
| `test_md5_known_vector` | Hash a known string; compare to RFC-reference digest |
| `test_sha1_known_vector` | NIST SHA-1 test vector |
| `test_sha256_known_vector` | NIST SHA-256 test vector |
| `test_hash_empty_string` | Edge case: empty input |
| `test_hash_unicode` | Multi-byte (UTF-8) input |
| `test_hash_large_input` | 10 MB random bytes — no crash / memory issue |
| `test_hash_determinism` | Same input always yields same digest |
| `test_md5_collision_awareness` | Different strings produce different digests (basic) |

#### Known test vectors

```
Input (ASCII)   : "SecureVault2026"
MD5             : d4f3a2b1c9e87654321fedcba0987654   # illustrative
SHA-1           : 3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2c
SHA-256         : 9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08
```

> [!NOTE]
> MD5 and SHA-1 are included for **legacy / educational** purposes only. SecureVault does not use them for security-critical operations. Tests verify correct implementation, not security suitability.

---

### 2.2 Password Hashing (Argon2 · bcrypt)

#### What is tested

| Test case | Description |
|---|---|
| `test_argon2_hash_not_plaintext` | Hash ≠ original password |
| `test_argon2_verify_correct` | Correct password verifies successfully |
| `test_argon2_verify_wrong` | Wrong password raises / returns False |
| `test_argon2_unique_salts` | Two hashes of the same password differ |
| `test_argon2_timing_safe` | Verification time is not trivially short (> 10 ms) |
| `test_bcrypt_hash_not_plaintext` | Same as above for bcrypt |
| `test_bcrypt_verify_correct` | Correct password passes verification |
| `test_bcrypt_verify_wrong` | Wrong password fails verification |
| `test_bcrypt_unique_salts` | Hashes differ across calls |
| `test_bcrypt_cost_factor` | Work factor is extracted and ≥ 12 |
| `test_empty_password_rejected` | Empty string password raises `ValueError` |
| `test_long_password` | 512-character password handled correctly |

---

### 2.3 AES-256-GCM Encryption/Decryption

#### What is tested

| Test case | Description |
|---|---|
| `test_encrypt_returns_bytes` | Ciphertext is `bytes` |
| `test_ciphertext_differs_from_plaintext` | No identity encryption |
| `test_decrypt_roundtrip` | `decrypt(encrypt(msg, key), key) == msg` |
| `test_unique_nonces` | Two encryptions of the same plaintext differ |
| `test_wrong_key_fails` | Decryption with wrong key raises `InvalidTag` |
| `test_tampered_ciphertext_fails` | Bit-flip in ciphertext raises `InvalidTag` |
| `test_tampered_tag_fails` | Bit-flip in GCM tag raises `InvalidTag` |
| `test_tampered_aad_fails` | Modified AAD fails authentication |
| `test_empty_plaintext` | Zero-byte plaintext encrypts/decrypts correctly |
| `test_large_plaintext` | 50 MB plaintext — no crash |
| `test_key_length_validation` | Keys ≠ 32 bytes raise `ValueError` |
| `test_nonce_length_validation` | Nonces ≠ 12 bytes raise `ValueError` |

---

### 2.4 HMAC Generation & Verification

#### What is tested

| Test case | Description |
|---|---|
| `test_hmac_generate_returns_hex` | Output is a valid hex string |
| `test_hmac_known_vector` | RFC 4231 test vector passes |
| `test_hmac_verify_correct` | Correct HMAC verifies |
| `test_hmac_verify_wrong_signature` | Tampered signature fails |
| `test_hmac_verify_wrong_message` | Correct sig on different message fails |
| `test_hmac_constant_time` | Uses `hmac.compare_digest`, not `==` |
| `test_hmac_empty_message` | Empty message handled |
| `test_hmac_different_keys` | Same message, different keys → different HMACs |

---

### 2.5 API Endpoint Tests (Flask Test Client)

#### Endpoints covered

| Method | Route | Tests |
|---|---|---|
| `POST` | `/api/hash` | 200 OK with correct digest; 400 on missing body |
| `POST` | `/api/password/hash` | 200 with hashed output; 400 on empty password |
| `POST` | `/api/password/verify` | 200 true/false; 400 on schema error |
| `POST` | `/api/encrypt` | 200 with ciphertext; 400 on missing key |
| `POST` | `/api/decrypt` | 200 with plaintext; 422 on tampered data |
| `POST` | `/api/hmac/generate` | 200 with HMAC; 400 on missing fields |
| `POST` | `/api/hmac/verify` | 200 with result; 400 on schema error |
| `GET`  | `/api/health` | 200 `{"status":"ok"}` |

#### Test patterns

- **Happy path** — valid JSON payload → `2xx` response with expected structure.
- **Schema validation** — missing / extra / wrong-type fields → `400 Bad Request`.
- **Auth** — routes requiring a session token return `401` without it.
- **Rate limiting** — repeated requests beyond threshold return `429`.
- **Content-Type** — sending `text/plain` instead of `application/json` returns `415`.

---

## 3. Frontend Testing

### 3.1 Component Testing

**Toolchain:** Jest · React Testing Library (`@testing-library/react`) · `jest-dom`

#### Components and their tests

| Component | Location | Tests |
|---|---|---|
| `HashTool` | `components/tools/` | Renders input; calls API on submit; displays result |
| `PasswordHasher` | `components/tools/` | Algorithm selector; strength indicator; copy button |
| `EncryptionTool` | `components/tools/` | Key/IV generation; encrypts; decrypts; error states |
| `HmacTool` | `components/tools/` | Generates + verifies HMAC; shows pass/fail badge |
| `LoginForm` | `components/auth/` | Validates empty fields; submit triggers auth flow |
| `Dashboard` | `components/dashboard/` | Renders tool cards; navigation links correct |
| `Navbar` | `components/layout/` | Shows user info; logout clears session |

#### Testing approach

```typescript
// Example: HashTool component test
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { HashTool } from '@/components/tools/HashTool';
import { server } from '../mocks/server'; // msw mock server
import { rest } from 'msw';

test('displays SHA-256 hash after form submission', async () => {
  server.use(
    rest.post('/api/hash', (req, res, ctx) =>
      res(ctx.json({ algorithm: 'sha256', digest: 'abc123...', input: 'hello' }))
    )
  );

  render(<HashTool />);
  fireEvent.change(screen.getByLabelText(/input/i), { target: { value: 'hello' } });
  fireEvent.click(screen.getByRole('button', { name: /hash/i }));

  await waitFor(() => {
    expect(screen.getByTestId('hash-result')).toHaveTextContent('abc123...');
  });
});
```

#### Accessibility checks

- All interactive elements have accessible labels (`aria-label` or associated `<label>`).
- Keyboard navigation tested with `userEvent.tab()`.
- Color contrast verified via `jest-axe`.

---

### 3.2 API Integration Testing

**Toolchain:** Jest · Mock Service Worker (`msw`) · `whatwg-fetch` polyfill

#### Mock server setup (`tests/mocks/handlers.ts`)

```typescript
import { rest } from 'msw';

export const handlers = [
  rest.post('/api/hash', (req, res, ctx) => {
    const { input, algorithm } = req.body as any;
    if (!input) return res(ctx.status(400), ctx.json({ error: 'Missing input' }));
    return res(ctx.json({ algorithm, digest: 'mocked-digest', input }));
  }),

  rest.post('/api/encrypt', (req, res, ctx) => {
    const { plaintext, key } = req.body as any;
    if (!key || key.length !== 64) return res(ctx.status(400), ctx.json({ error: 'Invalid key' }));
    return res(ctx.json({ ciphertext: 'mocked-ciphertext', nonce: 'mocked-nonce', tag: 'mocked-tag' }));
  }),

  rest.post('/api/decrypt', (_req, res, ctx) =>
    res(ctx.json({ plaintext: 'decrypted-text' }))
  ),
];
```

#### Integration test scenarios

| Scenario | Expected behaviour |
|---|---|
| Network error | UI shows "Connection failed" error message |
| 400 Bad Request | Inline field-level error displayed |
| 401 Unauthorized | User redirected to `/auth/login` |
| 422 Unprocessable | Specific crypto error message shown |
| 500 Server Error | Generic "Something went wrong" banner |
| Slow response (> 3 s) | Loading spinner visible |

---

## 4. Manual Testing Checklist

Run this checklist before every release. Mark each item ✅ / ❌.

### 4.1 Application Launch

- [ ] App starts without console errors (`npm run dev`)
- [ ] Backend Flask server responds at `http://localhost:5000/api/health`
- [ ] Frontend loads at `http://localhost:3000`
- [ ] Dark / light mode toggle works

### 4.2 Authentication

- [ ] Register with a new email → redirected to dashboard
- [ ] Login with correct credentials → session set
- [ ] Login with wrong password → error message shown
- [ ] Session expires after configured timeout → redirected to login
- [ ] Logout clears session and redirects

### 4.3 Hashing Tool

- [ ] MD5 of `"hello"` → `5d41402abc4b2a76b9719d911017c592`
- [ ] SHA-1 of `"hello"` → `aaf4c61ddcc5e8a2dabede0f3b482cd9aea9434d`
- [ ] SHA-256 of `"hello"` → `2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824`
- [ ] Empty input shows validation error
- [ ] Copy button copies digest to clipboard

### 4.4 Password Hashing Tool

- [ ] Argon2 produces a hash starting with `$argon2`
- [ ] bcrypt produces a hash starting with `$2b$`
- [ ] Verify: correct password returns "Match ✅"
- [ ] Verify: wrong password returns "No Match ❌"
- [ ] Work factor selector changes output (bcrypt cost 10 vs 12)

### 4.5 AES-256-GCM Tool

- [ ] Encrypt plaintext with a 256-bit key → ciphertext + nonce + tag displayed
- [ ] Decrypt using correct key/nonce/tag → original plaintext restored
- [ ] Decrypt with wrong key → "Decryption failed: authentication error"
- [ ] Tampered ciphertext → decryption error displayed (not a crash)
- [ ] "Generate Key" button produces a fresh 32-byte hex key each click
- [ ] Key length validation: < 64 hex chars shows inline error

### 4.6 HMAC Tool

- [ ] Generate HMAC-SHA256 for a message and secret key
- [ ] Verify with correct inputs → "Valid ✅"
- [ ] Verify with tampered message → "Invalid ❌"
- [ ] Verify with wrong key → "Invalid ❌"
- [ ] Empty key shows validation error

### 4.7 Responsiveness & Cross-browser

- [ ] Desktop (1440 px) — no overflow
- [ ] Tablet (768 px) — layout adapts
- [ ] Mobile (375 px) — all tools usable
- [ ] Chrome, Firefox, Safari — no console errors

---

## 5. Test Data Examples

### 5.1 Hash Inputs

```
plaintext  : "SecureVault"
MD5        : 1a79a4d60de6718e8e5b326e338ae533
SHA-1      : 8c3c3f9cbff50c86c8e0a7f9aaedfc54f1d4f30b
SHA-256    : 1f40fc92da241694750979ee6cf582f2d5d7d28e18335de05abc54d0560e0f53
```

```
plaintext  : ""   (empty string)
MD5        : d41d8cd98f00b204e9800998ecf8427e
SHA-1      : da39a3ee5e6b4b0d3255bfef95601890afd80709
SHA-256    : e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
```

### 5.2 Password Hash Examples

```
password   : "P@ssw0rd!SecureVault"
argon2id   : $argon2id$v=19$m=65536,t=3,p=4$<salt>$<hash>
bcrypt     : $2b$12$<salt><hash>
```

### 5.3 AES-256-GCM Vectors

```
key (hex)  : 603deb1015ca71be2b73aef0857d77811f352c073b6108d72d9810a30914dfe
nonce (hex): 39f23369a9d9bacfa530e26304231461
plaintext  : "Hello, SecureVault!"
ciphertext : <base64-encoded>
tag        : <base64-encoded 16-byte auth tag>
```

> [!IMPORTANT]
> Never reuse the nonce with the same key. Each encryption call must generate a fresh 12-byte nonce via `os.urandom(12)`.

### 5.4 HMAC-SHA256 Vector

```
key        : "super-secret-hmac-key-32bytes!!!"
message    : "authenticate this payload"
HMAC-SHA256: 5b4c3d2e1f0a9b8c7d6e5f4a3b2c1d0e9f8a7b6c5d4e3f2a1b0c9d8e7f6a5b4
```

### 5.5 API Payloads

```json
// POST /api/hash
{ "input": "SecureVault", "algorithm": "sha256" }

// POST /api/password/hash
{ "password": "P@ssw0rd!SecureVault", "algorithm": "argon2id" }

// POST /api/password/verify
{ "password": "P@ssw0rd!SecureVault", "hash": "$argon2id$v=19$..." }

// POST /api/encrypt
{
  "plaintext": "Hello, SecureVault!",
  "key": "603deb1015ca71be2b73aef0857d77811f352c073b6108d72d9810a30914dfe"
}

// POST /api/hmac/generate
{ "message": "authenticate this payload", "key": "super-secret-hmac-key-32bytes!!!" }
```

---

## 6. Sample pytest Code

### `tests/conftest.py`

```python
import pytest
from backend.app import create_app   # adjust import to your factory location

@pytest.fixture(scope="session")
def app():
    app = create_app(testing=True)
    app.config.update({
        "TESTING": True,
        "SECRET_KEY": "test-secret-key",
    })
    yield app

@pytest.fixture
def client(app):
    return app.test_client()

# ── Crypto fixtures ────────────────────────────────────────────────────────────

@pytest.fixture
def aes_key():
    """Fixed 256-bit test key (hex)."""
    return bytes.fromhex(
        "603deb1015ca71be2b73aef0857d77811f352c073b6108d72d9810a30914dfe"
    )

@pytest.fixture
def hmac_key():
    return b"super-secret-hmac-key-32bytes!!!"

@pytest.fixture
def sample_plaintext():
    return b"Hello, SecureVault!"
```

---

### `tests/test_hash_functions.py`

```python
import hashlib
import pytest
from backend.modules.hashing import compute_hash   # adapt to your module


# ── Known-vector tests ─────────────────────────────────────────────────────────

class TestMD5:
    def test_known_vector(self):
        result = compute_hash("hello", "md5")
        assert result == "5d41402abc4b2a76b9719d911017c592"

    def test_empty_string(self):
        result = compute_hash("", "md5")
        assert result == "d41d8cd98f00b204e9800998ecf8427e"

    def test_determinism(self):
        assert compute_hash("SecureVault", "md5") == compute_hash("SecureVault", "md5")

    def test_unicode_input(self):
        result = compute_hash("こんにちは", "md5")
        expected = hashlib.md5("こんにちは".encode()).hexdigest()
        assert result == expected


class TestSHA1:
    def test_known_vector(self):
        result = compute_hash("hello", "sha1")
        assert result == "aaf4c61ddcc5e8a2dabede0f3b482cd9aea9434d"

    def test_empty_string(self):
        result = compute_hash("", "sha1")
        assert result == "da39a3ee5e6b4b0d3255bfef95601890afd80709"


class TestSHA256:
    def test_known_vector(self):
        result = compute_hash("hello", "sha256")
        assert result == "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"

    def test_empty_string(self):
        result = compute_hash("", "sha256")
        assert result == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"

    def test_large_input(self):
        big = "A" * 10_000_000
        result = compute_hash(big, "sha256")
        expected = hashlib.sha256(big.encode()).hexdigest()
        assert result == expected

    def test_unsupported_algorithm(self):
        with pytest.raises(ValueError, match="Unsupported algorithm"):
            compute_hash("hello", "md7")
```

---

### `tests/test_password_hashing.py`

```python
import time
import pytest
from backend.modules.password_hashing import hash_password, verify_password


class TestArgon2:
    def test_hash_not_plaintext(self):
        h = hash_password("P@ssw0rd!", "argon2id")
        assert h != "P@ssw0rd!"
        assert h.startswith("$argon2")

    def test_verify_correct(self):
        h = hash_password("P@ssw0rd!", "argon2id")
        assert verify_password("P@ssw0rd!", h, "argon2id") is True

    def test_verify_wrong_password(self):
        h = hash_password("P@ssw0rd!", "argon2id")
        assert verify_password("WrongPass", h, "argon2id") is False

    def test_unique_salts(self):
        h1 = hash_password("P@ssw0rd!", "argon2id")
        h2 = hash_password("P@ssw0rd!", "argon2id")
        assert h1 != h2

    def test_timing_not_trivial(self):
        start = time.monotonic()
        hash_password("P@ssw0rd!", "argon2id")
        elapsed = time.monotonic() - start
        assert elapsed > 0.01, "Hashing is suspiciously fast — check work parameters"

    def test_empty_password_rejected(self):
        with pytest.raises(ValueError):
            hash_password("", "argon2id")

    def test_long_password(self):
        long_pw = "X" * 512
        h = hash_password(long_pw, "argon2id")
        assert verify_password(long_pw, h, "argon2id") is True


class TestBcrypt:
    def test_hash_format(self):
        h = hash_password("P@ssw0rd!", "bcrypt")
        assert h.startswith("$2b$")

    def test_verify_correct(self):
        h = hash_password("P@ssw0rd!", "bcrypt")
        assert verify_password("P@ssw0rd!", h, "bcrypt") is True

    def test_verify_wrong_password(self):
        h = hash_password("P@ssw0rd!", "bcrypt")
        assert verify_password("WrongPass", h, "bcrypt") is False

    def test_unique_salts(self):
        h1 = hash_password("P@ssw0rd!", "bcrypt")
        h2 = hash_password("P@ssw0rd!", "bcrypt")
        assert h1 != h2

    def test_cost_factor_minimum(self):
        import re
        h = hash_password("P@ssw0rd!", "bcrypt")
        cost = int(re.search(r"\$2b\$(\d+)\$", h).group(1))
        assert cost >= 12, f"bcrypt cost {cost} is too low; use ≥ 12 in production"
```

---

### `tests/test_encryption.py`

```python
import os
import pytest
from cryptography.exceptions import InvalidTag
from backend.modules.encryption import encrypt_aes_gcm, decrypt_aes_gcm


class TestAESGCM:
    def test_encrypt_returns_bytes(self, aes_key, sample_plaintext):
        ciphertext, nonce, tag = encrypt_aes_gcm(sample_plaintext, aes_key)
        assert isinstance(ciphertext, bytes)
        assert isinstance(nonce, bytes) and len(nonce) == 12
        assert isinstance(tag, bytes) and len(tag) == 16

    def test_ciphertext_differs_from_plaintext(self, aes_key, sample_plaintext):
        ciphertext, _, _ = encrypt_aes_gcm(sample_plaintext, aes_key)
        assert ciphertext != sample_plaintext

    def test_decrypt_roundtrip(self, aes_key, sample_plaintext):
        ciphertext, nonce, tag = encrypt_aes_gcm(sample_plaintext, aes_key)
        recovered = decrypt_aes_gcm(ciphertext, aes_key, nonce, tag)
        assert recovered == sample_plaintext

    def test_unique_nonces(self, aes_key, sample_plaintext):
        _, nonce1, _ = encrypt_aes_gcm(sample_plaintext, aes_key)
        _, nonce2, _ = encrypt_aes_gcm(sample_plaintext, aes_key)
        assert nonce1 != nonce2  # statistically guaranteed with os.urandom(12)

    def test_wrong_key_fails(self, sample_plaintext):
        key1 = os.urandom(32)
        key2 = os.urandom(32)
        ciphertext, nonce, tag = encrypt_aes_gcm(sample_plaintext, key1)
        with pytest.raises(InvalidTag):
            decrypt_aes_gcm(ciphertext, key2, nonce, tag)

    def test_tampered_ciphertext_fails(self, aes_key, sample_plaintext):
        ciphertext, nonce, tag = encrypt_aes_gcm(sample_plaintext, aes_key)
        tampered = bytes([ciphertext[0] ^ 0xFF]) + ciphertext[1:]
        with pytest.raises(InvalidTag):
            decrypt_aes_gcm(tampered, aes_key, nonce, tag)

    def test_tampered_tag_fails(self, aes_key, sample_plaintext):
        ciphertext, nonce, tag = encrypt_aes_gcm(sample_plaintext, aes_key)
        bad_tag = bytes([tag[0] ^ 0x01]) + tag[1:]
        with pytest.raises(InvalidTag):
            decrypt_aes_gcm(ciphertext, aes_key, nonce, bad_tag)

    def test_empty_plaintext(self, aes_key):
        ct, nonce, tag = encrypt_aes_gcm(b"", aes_key)
        assert decrypt_aes_gcm(ct, aes_key, nonce, tag) == b""

    def test_key_length_validation(self, sample_plaintext):
        with pytest.raises(ValueError, match="Key must be 32 bytes"):
            encrypt_aes_gcm(sample_plaintext, b"tooshort")

    def test_aad_authentication(self, aes_key, sample_plaintext):
        aad = b"associated-data"
        ct, nonce, tag = encrypt_aes_gcm(sample_plaintext, aes_key, aad=aad)
        with pytest.raises(InvalidTag):
            decrypt_aes_gcm(ct, aes_key, nonce, tag, aad=b"wrong-aad")
```

---

### `tests/test_hmac.py`

```python
import hmac as hmac_mod
import hashlib
import pytest
from backend.modules.hmac_utils import generate_hmac, verify_hmac


class TestHMAC:
    def test_generate_returns_hex(self, hmac_key):
        result = generate_hmac(b"test message", hmac_key)
        assert isinstance(result, str)
        int(result, 16)  # raises if not valid hex

    def test_known_vector(self):
        """RFC 4231 test vector #1."""
        key = bytes.fromhex("0b" * 20)
        msg = b"Hi There"
        expected = "b0344c61d8db38535ca8afceaf0bf12b881dc200c9833da726e9376c2e32cff7"
        assert generate_hmac(msg, key) == expected

    def test_verify_correct(self, hmac_key):
        msg = b"authenticate this payload"
        sig = generate_hmac(msg, hmac_key)
        assert verify_hmac(msg, sig, hmac_key) is True

    def test_verify_wrong_signature(self, hmac_key):
        msg = b"authenticate this payload"
        assert verify_hmac(msg, "deadbeef" * 8, hmac_key) is False

    def test_verify_wrong_message(self, hmac_key):
        msg = b"original"
        sig = generate_hmac(msg, hmac_key)
        assert verify_hmac(b"tampered", sig, hmac_key) is False

    def test_uses_constant_time_compare(self, hmac_key, monkeypatch):
        """Ensure compare_digest is used, not plain ==."""
        calls = []
        original = hmac_mod.compare_digest

        def spy(*args, **kwargs):
            calls.append(args)
            return original(*args, **kwargs)

        monkeypatch.setattr("backend.modules.hmac_utils.hmac.compare_digest", spy)
        verify_hmac(b"msg", generate_hmac(b"msg", hmac_key), hmac_key)
        assert len(calls) == 1, "compare_digest was not called"

    def test_empty_message(self, hmac_key):
        result = generate_hmac(b"", hmac_key)
        assert len(result) == 64  # SHA-256 → 32 bytes → 64 hex chars

    def test_different_keys_produce_different_hmacs(self):
        msg = b"same message"
        h1 = generate_hmac(msg, b"key-one-32-bytes-padding-xxxxxxx")
        h2 = generate_hmac(msg, b"key-two-32-bytes-padding-xxxxxxx")
        assert h1 != h2
```

---

### `tests/test_api_endpoints.py`

```python
import json
import pytest


class TestHealthEndpoint:
    def test_health_ok(self, client):
        resp = client.get("/api/health")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["status"] == "ok"


class TestHashEndpoint:
    def test_sha256_happy_path(self, client):
        resp = client.post(
            "/api/hash",
            json={"input": "hello", "algorithm": "sha256"},
        )
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["digest"] == "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"

    def test_missing_input_returns_400(self, client):
        resp = client.post("/api/hash", json={"algorithm": "sha256"})
        assert resp.status_code == 400

    def test_unsupported_algorithm_returns_400(self, client):
        resp = client.post("/api/hash", json={"input": "hi", "algorithm": "crc32"})
        assert resp.status_code == 400


class TestPasswordEndpoints:
    def test_hash_argon2(self, client):
        resp = client.post(
            "/api/password/hash",
            json={"password": "StrongPassword1!", "algorithm": "argon2id"},
        )
        assert resp.status_code == 200
        assert resp.get_json()["hash"].startswith("$argon2")

    def test_verify_correct_password(self, client):
        # First hash
        h_resp = client.post(
            "/api/password/hash",
            json={"password": "StrongPassword1!", "algorithm": "argon2id"},
        )
        h = h_resp.get_json()["hash"]
        # Then verify
        v_resp = client.post(
            "/api/password/verify",
            json={"password": "StrongPassword1!", "hash": h, "algorithm": "argon2id"},
        )
        assert v_resp.status_code == 200
        assert v_resp.get_json()["match"] is True

    def test_empty_password_returns_400(self, client):
        resp = client.post(
            "/api/password/hash",
            json={"password": "", "algorithm": "bcrypt"},
        )
        assert resp.status_code == 400


class TestEncryptionEndpoints:
    KEY_HEX = "603deb1015ca71be2b73aef0857d77811f352c073b6108d72d9810a30914dfe"

    def test_encrypt_returns_ciphertext(self, client):
        resp = client.post(
            "/api/encrypt",
            json={"plaintext": "Hello SecureVault", "key": self.KEY_HEX},
        )
        assert resp.status_code == 200
        data = resp.get_json()
        assert "ciphertext" in data and "nonce" in data and "tag" in data

    def test_decrypt_roundtrip(self, client):
        enc_resp = client.post(
            "/api/encrypt",
            json={"plaintext": "Hello SecureVault", "key": self.KEY_HEX},
        )
        payload = enc_resp.get_json()
        dec_resp = client.post("/api/decrypt", json={**payload, "key": self.KEY_HEX})
        assert dec_resp.status_code == 200
        assert dec_resp.get_json()["plaintext"] == "Hello SecureVault"

    def test_wrong_key_returns_422(self, client):
        enc_resp = client.post(
            "/api/encrypt",
            json={"plaintext": "Secret", "key": self.KEY_HEX},
        )
        payload = enc_resp.get_json()
        wrong_key = "a" * 64
        dec_resp = client.post("/api/decrypt", json={**payload, "key": wrong_key})
        assert dec_resp.status_code == 422


class TestHMACEndpoints:
    def test_generate_hmac(self, client):
        resp = client.post(
            "/api/hmac/generate",
            json={"message": "test payload", "key": "my-secret-key"},
        )
        assert resp.status_code == 200
        assert "hmac" in resp.get_json()

    def test_verify_valid_hmac(self, client):
        gen = client.post(
            "/api/hmac/generate",
            json={"message": "test payload", "key": "my-secret-key"},
        ).get_json()
        v = client.post(
            "/api/hmac/verify",
            json={"message": "test payload", "key": "my-secret-key", "hmac": gen["hmac"]},
        )
        assert v.status_code == 200
        assert v.get_json()["valid"] is True

    def test_tampered_message_invalid(self, client):
        gen = client.post(
            "/api/hmac/generate",
            json={"message": "original", "key": "my-secret-key"},
        ).get_json()
        v = client.post(
            "/api/hmac/verify",
            json={"message": "tampered", "key": "my-secret-key", "hmac": gen["hmac"]},
        )
        assert v.get_json()["valid"] is False
```

---

## 7. How to Run Tests

### 7.1 Prerequisites

```bash
# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# Install backend dependencies
pip install -r backend/requirements.txt

# Install test dependencies
pip install pytest pytest-cov pytest-xdist faker cryptography argon2-cffi bcrypt
```

### 7.2 Run All Backend Tests

```bash
cd /path/to/SecureVault

# Run all tests
pytest tests/

# With verbose output
pytest tests/ -v

# With coverage report
pytest tests/ --cov=backend --cov-report=term-missing --cov-report=html

# Run in parallel (4 workers)
pytest tests/ -n 4
```

### 7.3 Run Specific Test Files

```bash
# Hash function tests only
pytest tests/test_hash_functions.py -v

# Password hashing tests only
pytest tests/test_password_hashing.py -v

# Encryption tests only
pytest tests/test_encryption.py -v

# HMAC tests only
pytest tests/test_hmac.py -v

# API endpoint tests only
pytest tests/test_api_endpoints.py -v
```

### 7.4 Run Tests by Marker

```bash
# Mark tests in conftest.py with @pytest.mark.slow, then:
pytest tests/ -m "not slow"   # skip slow tests in CI
pytest tests/ -m slow         # only slow tests
```

### 7.5 Run Frontend Tests

```bash
cd frontend

# Install dependencies
npm install

# Run all Jest tests
npm test

# Run with coverage
npm test -- --coverage

# Watch mode (development)
npm test -- --watch

# Run a specific test file
npx jest components/tools/HashTool.test.tsx
```

### 7.6 Continuous Integration (GitHub Actions snippet)

```yaml
# .github/workflows/test.yml
name: SecureVault CI

on: [push, pull_request]

jobs:
  backend-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.11" }
      - run: pip install -r backend/requirements.txt pytest pytest-cov
      - run: pytest tests/ --cov=backend --cov-fail-under=90

  frontend-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: "20" }
      - run: cd frontend && npm ci && npm test -- --coverage --watchAll=false
```

---

## 8. Expected Test Results

### 8.1 Backend — Full Suite

```
============================= test session starts ==============================
platform darwin -- Python 3.11.x, pytest-8.x.x
collected 52 items

tests/test_hash_functions.py        ........          [  8 passed ]
tests/test_password_hashing.py      ...........       [ 11 passed ]
tests/test_encryption.py            ............      [ 12 passed ]
tests/test_hmac.py                  ........          [  8 passed ]
tests/test_api_endpoints.py         .............     [ 13 passed ]

============================== 52 passed in 14.73s =============================
```

### 8.2 Backend — Coverage Report

```
Name                              Stmts   Miss  Cover
─────────────────────────────────────────────────────
backend/modules/hashing.py           28      0   100%
backend/modules/password_hashing.py  41      2    95%
backend/modules/encryption.py        35      0   100%
backend/modules/hmac_utils.py        22      0   100%
backend/routes/hash_routes.py        30      3    90%
backend/routes/password_routes.py    38      3    92%
backend/routes/encrypt_routes.py     42      2    95%
backend/routes/hmac_routes.py        28      1    96%
─────────────────────────────────────────────────────
TOTAL                               264     11    96%
```

### 8.3 Frontend — Jest Output

```
 PASS  components/tools/HashTool.test.tsx
 PASS  components/tools/PasswordHasher.test.tsx
 PASS  components/tools/EncryptionTool.test.tsx
 PASS  components/tools/HmacTool.test.tsx
 PASS  components/auth/LoginForm.test.tsx
 PASS  components/dashboard/Dashboard.test.tsx
 PASS  components/layout/Navbar.test.tsx

Test Suites: 7 passed, 7 total
Tests:       41 passed, 41 total
Snapshots:   0 total
Time:        6.42 s
Coverage:    88.4% statements
```

### 8.4 Failure Examples (what bad output looks like)

```
FAILED tests/test_encryption.py::TestAESGCM::test_wrong_key_fails
  - Expected: InvalidTag raised
  - Got:      No exception — CRITICAL: authentication bypass!

FAILED tests/test_hmac.py::TestHMAC::test_uses_constant_time_compare
  - compare_digest was NOT called — timing attack vulnerability

FAILED tests/test_password_hashing.py::TestBcrypt::test_cost_factor_minimum
  - AssertionError: bcrypt cost 10 is too low; use ≥ 12 in production
```

> [!CAUTION]
> Any `FAILED` test in the crypto modules (`test_encryption`, `test_hmac`, `test_password_hashing`) must be treated as a **security defect** and resolved before deployment — not just a code quality issue.

---

*SecureVault Testing Guide — maintained by the SecureVault team.*
