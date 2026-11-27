"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import {
  ArrowRight,
  FolderLock,
  Hash,
  KeyRound,
  Lock,
  Shield,
  ShieldCheck,
} from "lucide-react";

const FEATURES = [
  {
    icon: Lock,
    title: "AES-256-GCM Encryption",
    desc: "Authenticated encryption with unique 96-bit nonces and 128-bit GCM tags. Plaintext keys are never stored.",
  },
  {
    icon: ShieldCheck,
    title: "HMAC-SHA256 Authentication",
    desc: "Canonical file metadata signed with a dedicated HMAC key and verified in constant time via hmac.compare_digest().",
  },
  {
    icon: Hash,
    title: "Message Digest Suite",
    desc: "SHA-256 for primary file integrity verification, alongside MD5 and SHA-1 for CIS practical comparison.",
  },
  {
    icon: KeyRound,
    title: "Argon2id & CSPRNG Keys",
    desc: "Memory-hard Argon2id password hashing and cryptographically secure random key generation via Python secrets.",
  },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-navy-900 text-slate-100 relative overflow-hidden">
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_top,_rgba(37,99,235,0.18),transparent_60%),radial-gradient(ellipse_at_bottom_right,_rgba(6,182,212,0.14),transparent_55%)]" />

      <header className="relative z-10 mx-auto flex max-w-6xl items-center justify-between px-6 py-6">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-blue-600 to-cyan-500 shadow-lg shadow-blue-500/25">
            <Shield className="h-5 w-5 text-white" />
          </div>
          <span className="text-xl font-bold gradient-text">SecureVault</span>
        </div>

        <div className="flex items-center gap-3">
          <Link
            href="/auth/login"
            className="rounded-xl px-4 py-2 text-sm text-slate-300 hover:bg-white/5 transition-colors"
          >
            Sign in
          </Link>
          <Link
            href="/auth/register"
            className="rounded-xl bg-gradient-to-r from-blue-600 to-cyan-500 px-4 py-2 text-sm font-medium text-white shadow-lg shadow-blue-500/25 hover:brightness-110 transition-all"
          >
            Get Started
          </Link>
        </div>
      </header>

      <main className="relative z-10 mx-auto max-w-6xl px-6 pt-16 pb-24">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          className="mx-auto max-w-3xl text-center"
        >
          <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-cyan-500/30 bg-cyan-500/10 px-3.5 py-1 text-xs font-medium text-cyan-300">
            <FolderLock className="h-3.5 w-3.5" />
            CIS Practical Integration • AES-256-GCM + HMAC-SHA256 + SHA-256
          </div>

          <h1 className="text-4xl font-bold tracking-tight sm:text-6xl">
            Enterprise-Grade Cryptography,{" "}
            <span className="gradient-text">Beautifully Verified</span>
          </h1>

          <p className="mt-6 text-lg text-slate-400">
            SecureVault combines authenticated AES-256-GCM file encryption, HMAC-SHA256 metadata
            authentication, and SHA-256/SHA-1/MD5 integrity verification in a unified Python Flask +
            Next.js platform.
          </p>

          <div className="mt-9 flex flex-wrap items-center justify-center gap-4">
            <Link
              href="/auth/register"
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-cyan-500 px-6 py-3 text-sm font-semibold text-white shadow-lg shadow-blue-500/30 hover:brightness-110 transition-all"
            >
              Launch Vault
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              href="/auth/login"
              className="inline-flex items-center gap-2 rounded-xl border border-white/10 bg-white/5 px-6 py-3 text-sm font-semibold text-slate-200 hover:bg-white/10 transition-all"
            >
              Sign in to Dashboard
            </Link>
          </div>
        </motion.div>

        <div className="mt-20 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {FEATURES.map((item, idx) => {
            const Icon = item.icon;
            return (
              <motion.div
                key={item.title}
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.1 * idx, duration: 0.4 }}
                className="glass rounded-2xl p-6 hover:border-cyan-500/30 transition-colors"
              >
                <div className="mb-4 flex h-10 w-10 items-center justify-center rounded-xl bg-blue-500/15 text-cyan-400">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="text-base font-semibold text-slate-100">{item.title}</h3>
                <p className="mt-2 text-sm text-slate-400 leading-relaxed">{item.desc}</p>
              </motion.div>
            );
          })}
        </div>
      </main>
    </div>
  );
}
