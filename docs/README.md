# SecureVault — Documentation Index

> **SecureVault** is a full-stack web application for secure credential management, cryptographic tooling, and access control. This index is your starting point for every piece of project documentation.

---

## 📂 Documentation Files

| File | Description |
|------|-------------|
| [`README.md`](./README.md) | **This file.** Documentation index, navigation guide, and quick-links for all audiences. |
| [`ARCHITECTURE.md`](./ARCHITECTURE.md) | High-level system architecture: component diagram, data-flow overview, and technology choices for both frontend and backend. |
| [`SETUP.md`](./SETUP.md) | Step-by-step environment setup for local development — prerequisites, installation, environment variables, and first-run instructions. |
| [`API.md`](./API.md) | Complete REST API reference: endpoints, request/response schemas, authentication headers, and example `curl` calls for every route. |
| [`AUTH.md`](./AUTH.md) | Authentication & authorisation design — session strategy, JWT claims, role-based access control (RBAC), and security considerations. |
| [`CRYPTO.md`](./CRYPTO.md) | Cryptographic modules reference — algorithms used (AES-256-GCM, bcrypt, PBKDF2, RSA), key-management lifecycle, and tool usage guide. |
| [`DATABASE.md`](./DATABASE.md) | Data models, schema diagrams, storage layer design, and migration/seeding instructions. |
| [`FRONTEND.md`](./FRONTEND.md) | Frontend guide — Next.js app-router layout, page & component inventory, state management, and UI theming conventions. |
| [`TESTING.md`](./TESTING.md) | Testing strategy: unit, integration, and end-to-end test suites; how to run them, coverage targets, and CI pipeline overview. |
| [`SECURITY.md`](./SECURITY.md) | Security posture document — threat model, OWASP mapping, known mitigations, disclosure policy, and audit checklist. |
| [`CONTRIBUTING.md`](./CONTRIBUTING.md) | Contribution workflow: branching strategy, commit conventions, pull-request checklist, and code-review guidelines. |
| [`CHANGELOG.md`](./CHANGELOG.md) | Version history following [Keep a Changelog](https://keepachangelog.com) and [SemVer](https://semver.org). |

---

## 🗺️ How to Navigate the Docs

The documentation is split into **three layers**:

```
docs/
├── README.md          ← You are here (index & navigation)
│
├── Conceptual          ← Understand what & why
│   ├── ARCHITECTURE.md
│   ├── AUTH.md
│   ├── CRYPTO.md
│   └── SECURITY.md
│
├── Operational         ← Set up, run & deploy
│   ├── SETUP.md
│   ├── DATABASE.md
│   └── TESTING.md
│
└── Reference           ← Look things up
    ├── API.md
    ├── FRONTEND.md
    ├── CONTRIBUTING.md
    └── CHANGELOG.md
```

**Recommended reading order** if you're brand new to the project:

1. `ARCHITECTURE.md` — get the big picture  
2. `SETUP.md` — get the app running locally  
3. `AUTH.md` + `CRYPTO.md` — understand the security model  
4. `API.md` + `FRONTEND.md` — build features  
5. `TESTING.md` + `CONTRIBUTING.md` — ship confidently  

---

## ⚡ Quick Links

### 👩‍💻 Developers

| Goal | Go to |
|------|-------|
| Clone & run locally | [`SETUP.md`](./SETUP.md) |
| Understand the codebase structure | [`ARCHITECTURE.md`](./ARCHITECTURE.md) |
| Call a backend endpoint | [`API.md`](./API.md) |
| Work on the frontend | [`FRONTEND.md`](./FRONTEND.md) |
| Handle auth / sessions | [`AUTH.md`](./AUTH.md) |
| Use or extend crypto tools | [`CRYPTO.md`](./CRYPTO.md) |
| Write or run tests | [`TESTING.md`](./TESTING.md) |
| Submit a pull request | [`CONTRIBUTING.md`](./CONTRIBUTING.md) |

---

### 🎓 Students

| Goal | Go to |
|------|-------|
| Understand what SecureVault does | [`ARCHITECTURE.md`](./ARCHITECTURE.md) |
| Learn how passwords are stored securely | [`CRYPTO.md`](./CRYPTO.md) |
| Explore JWT-based authentication | [`AUTH.md`](./AUTH.md) |
| See how the database is modelled | [`DATABASE.md`](./DATABASE.md) |
| Follow the data from frontend to backend | [`API.md`](./API.md) → [`ARCHITECTURE.md`](./ARCHITECTURE.md) |
| Understand security trade-offs | [`SECURITY.md`](./SECURITY.md) |

---

### 🔍 Examiners / Assessors

| Goal | Go to |
|------|-------|
| Get a project overview | [`ARCHITECTURE.md`](./ARCHITECTURE.md) |
| Verify security requirements | [`SECURITY.md`](./SECURITY.md) + [`AUTH.md`](./AUTH.md) |
| Review cryptographic implementation | [`CRYPTO.md`](./CRYPTO.md) |
| Inspect the full API surface | [`API.md`](./API.md) |
| Check test coverage and methodology | [`TESTING.md`](./TESTING.md) |
| See version history and decisions | [`CHANGELOG.md`](./CHANGELOG.md) |
| Understand data persistence | [`DATABASE.md`](./DATABASE.md) |

---

## 🏗️ Project Layout (Top-Level)

```
SecureVault/
├── backend/
│   ├── models/        # Data models / ORM schemas
│   ├── modules/       # Core business logic (crypto, vault, etc.)
│   ├── routes/        # Express / API route handlers
│   ├── services/      # Service layer (auth, email, tokens)
│   └── storage/       # Storage adapters and DB connectors
│
├── frontend/
│   ├── app/           # Next.js App Router (pages & layouts)
│   │   ├── api/       # Next.js API route handlers (edge/server)
│   │   ├── auth/      # Login, register, password-reset pages
│   │   ├── dashboard/ # Authenticated dashboard pages
│   │   └── tools/     # Crypto / utility tool pages
│   ├── components/    # Reusable React components
│   │   ├── auth/      # Auth-specific UI components
│   │   ├── dashboard/ # Dashboard widgets
│   │   ├── layout/    # Shell, navbar, sidebar
│   │   ├── tools/     # Crypto tool components
│   │   └── ui/        # Shared design-system primitives
│   ├── hooks/         # Custom React hooks
│   ├── lib/           # Utility functions and API clients
│   ├── public/        # Static assets
│   └── types/         # TypeScript type definitions
│
└── docs/              # ← You are here
```

---

## 📋 Documentation Standards

- All docs are written in **GitHub-flavoured Markdown**.
- Code examples use fenced code blocks with language identifiers.
- Each doc file begins with a one-line summary and a brief introduction.
- API examples include both `curl` snippets and expected JSON responses.
- Diagrams use [Mermaid](https://mermaid.js.org) syntax where applicable.

---

*Last updated: November 2026 · SecureVault project · CIS coursework*
