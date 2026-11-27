"use client";

import { useState } from "react";
import { CheckCircle2, Hash, ShieldAlert } from "lucide-react";
import { DashboardLayout } from "@/components/layout/DashboardLayout";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { CopyButton } from "@/components/ui/copy-button";
import { Input } from "@/components/ui/input";
import { cryptoApi } from "@/lib/api";
import type { HashResult } from "@/types";

const ALGOS = ["sha256", "sha1", "md5", "sha512"] as const;

export default function HashToolPage() {
  const [text, setText] = useState("SecureVault CIS Practical 1");
  const [algo, setAlgo] = useState<string>("sha256");
  const [result, setResult] = useState<HashResult | null>(null);
  const [loading, setLoading] = useState(false);

  const [hash1, setHash1] = useState("");
  const [hash2, setHash2] = useState("");
  const [cmpResult, setCmpResult] = useState<{ match: boolean; message: string } | null>(null);

  const handleHash = async () => {
    setLoading(true);
    try {
      const res = await cryptoApi.hashText(text, algo);
      setResult(res);
    } finally {
      setLoading(false);
    }
  };

  const handleCompare = async () => {
    if (!hash1 || !hash2) return;
    const res = await cryptoApi.compareHashes(hash1, hash2);
    setCmpResult(res);
  };

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold gradient-text">
            Message Digest Calculator (Practical Assignment 1)
          </h1>
          <p className="text-sm text-slate-400">
            Computed on the Python Flask backend using hashlib (SHA-256, SHA-1, MD5, SHA-512)
          </p>
        </div>

        <Card className="space-y-4">
          <div className="flex flex-wrap gap-2">
            {ALGOS.map((a) => (
              <button
                key={a}
                type="button"
                onClick={() => setAlgo(a)}
                className={`rounded-xl px-4 py-2 text-xs font-semibold uppercase transition-all ${
                  algo === a
                    ? "bg-gradient-to-r from-blue-600 to-cyan-500 text-white"
                    : "border border-white/10 bg-white/5 text-slate-300 hover:bg-white/10"
                }`}
              >
                {a}
              </button>
            ))}
          </div>

          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            rows={4}
            placeholder="Enter text to compute message digest..."
            className="w-full rounded-xl border border-white/10 bg-white/[0.04] p-3.5 text-sm text-slate-100 focus:border-blue-500/60 focus:outline-none"
          />

          <Button onClick={handleHash} isLoading={loading}>
            <Hash className="h-4 w-4" />
            Compute {algo.toUpperCase()} Digest
          </Button>

          {result && (
            <div className="rounded-xl border border-white/10 bg-black/30 p-4 space-y-2">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Badge variant={result.security === "secure" ? "success" : "warning"}>
                    {result.algorithm.toUpperCase()} ({result.security})
                  </Badge>
                  <span className="text-xs text-slate-400">{result.length} hex chars</span>
                </div>
                <CopyButton text={result.hash} />
              </div>
              <p className="font-mono text-xs text-cyan-300 break-all">{result.hash}</p>
            </div>
          )}
        </Card>

        <Card className="space-y-4">
          <h2 className="text-sm font-semibold text-slate-200">
            Timing-Safe Hash Comparison (hmac.compare_digest)
          </h2>
          <div className="grid gap-4 md:grid-cols-2">
            <Input
              label="Original Hash"
              placeholder="Paste first digest..."
              value={hash1}
              onChange={(e) => setHash1(e.target.value)}
            />
            <Input
              label="Calculated Hash"
              placeholder="Paste second digest..."
              value={hash2}
              onChange={(e) => setHash2(e.target.value)}
            />
          </div>
          <Button variant="secondary" onClick={handleCompare}>
            Compare Hashes
          </Button>

          {cmpResult && (
            <div
              className={`flex items-center gap-2 rounded-xl border p-3 text-sm ${
                cmpResult.match
                  ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
                  : "border-red-500/30 bg-red-500/10 text-red-300"
              }`}
            >
              {cmpResult.match ? (
                <CheckCircle2 className="h-4 w-4" />
              ) : (
                <ShieldAlert className="h-4 w-4" />
              )}
              {cmpResult.message}
            </div>
          )}
        </Card>
      </div>
    </DashboardLayout>
  );
}
