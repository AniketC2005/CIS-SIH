"use client";

import { useState } from "react";
import { KeyRound } from "lucide-react";
import { DashboardLayout } from "@/components/layout/DashboardLayout";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { CopyButton } from "@/components/ui/copy-button";
import { cryptoApi } from "@/lib/api";

export default function KeyGenPage() {
  const [length, setLength] = useState(32);
  const [format, setFormat] = useState<"hex" | "base64" | "urlsafe">("hex");
  const [result, setResult] = useState<{
    key: string;
    format: string;
    length_bytes: number;
    entropy_bits: number;
  } | null>(null);
  const [loading, setLoading] = useState(false);

  const handleGenerate = async () => {
    setLoading(true);
    try {
      const res = await cryptoApi.generateKey(length, format);
      setResult(res);
    } finally {
      setLoading(false);
    }
  };

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold gradient-text">CSPRNG Key Generator</h1>
          <p className="text-sm text-slate-400">
            Cryptographically secure random keys generated via Python&apos;s secrets module
          </p>
        </div>

        <Card className="space-y-5">
          <div>
            <div className="mb-2 flex items-center justify-between text-xs text-slate-300">
              <span>Key Length</span>
              <span className="font-mono text-cyan-300">
                {length} bytes ({length * 8} bits)
              </span>
            </div>
            <input
              type="range"
              min={16}
              max={128}
              step={8}
              value={length}
              onChange={(e) => setLength(Number(e.target.value))}
              className="w-full accent-cyan-400"
            />
          </div>

          <div className="flex gap-2">
            {(["hex", "base64", "urlsafe"] as const).map((f) => (
              <button
                key={f}
                type="button"
                onClick={() => setFormat(f)}
                className={`rounded-xl px-4 py-2 text-xs font-semibold uppercase ${
                  format === f
                    ? "bg-gradient-to-r from-blue-600 to-cyan-500 text-white"
                    : "border border-white/10 bg-white/5 text-slate-300"
                }`}
              >
                {f}
              </button>
            ))}
          </div>

          <Button onClick={handleGenerate} isLoading={loading}>
            <KeyRound className="h-4 w-4" />
            Generate Secure Key
          </Button>

          {result && (
            <div className="rounded-xl border border-white/10 bg-black/30 p-4 space-y-2">
              <div className="flex items-center justify-between">
                <Badge variant="info">
                  {result.entropy_bits}-bit entropy • {result.format.toUpperCase()}
                </Badge>
                <CopyButton text={result.key} />
              </div>
              <p className="font-mono text-xs text-cyan-300 break-all">{result.key}</p>
            </div>
          )}
        </Card>
      </div>
    </DashboardLayout>
  );
}
