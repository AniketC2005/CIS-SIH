"use client";

import { useState } from "react";
import { CheckCircle2, ShieldAlert, ShieldCheck } from "lucide-react";
import { DashboardLayout } from "@/components/layout/DashboardLayout";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { CopyButton } from "@/components/ui/copy-button";
import { Input } from "@/components/ui/input";
import { cryptoApi } from "@/lib/api";
import type { HMACResult } from "@/types";

export default function HmacToolPage() {
  const [message, setMessage] = useState("Confidential metadata packet");
  const [keyInput, setKeyInput] = useState("");
  const [genResult, setGenResult] = useState<HMACResult | null>(null);
  const [loading, setLoading] = useState(false);

  const [verifyMsg, setVerifyMsg] = useState("");
  const [verifyKey, setVerifyKey] = useState("");
  const [verifyTag, setVerifyTag] = useState("");
  const [verifyOut, setVerifyOut] = useState<{ valid: boolean; message: string } | null>(null);

  const handleGenerate = async () => {
    setLoading(true);
    try {
      const res = await cryptoApi.generateHmac(message, keyInput || undefined);
      setGenResult(res);
      setVerifyMsg(message);
      setVerifyKey(res.key_hex);
      setVerifyTag(res.hmac_hex);
    } finally {
      setLoading(false);
    }
  };

  const handleVerify = async () => {
    if (!verifyMsg || !verifyKey || !verifyTag) return;
    const res = await cryptoApi.verifyHmac(verifyMsg, verifyKey, verifyTag);
    setVerifyOut(res);
  };

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold gradient-text">
            HMAC-SHA256 Authentication (Practical Assignment 2)
          </h1>
          <p className="text-sm text-slate-400">
            Generate and verify keyed-hash message authentication codes using Python hmac + hashlib
          </p>
        </div>

        <Card className="space-y-4">
          <h2 className="text-sm font-semibold text-slate-200">1. Generate HMAC-SHA256</h2>
          <textarea
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            rows={3}
            className="w-full rounded-xl border border-white/10 bg-white/[0.04] p-3.5 text-sm text-slate-100 focus:border-blue-500/60 focus:outline-none"
          />
          <Input
            label="Secret Key (optional — leave blank to auto-generate a 256-bit key)"
            placeholder="Hex key or passphrase"
            value={keyInput}
            onChange={(e) => setKeyInput(e.target.value)}
          />
          <Button onClick={handleGenerate} isLoading={loading}>
            <ShieldCheck className="h-4 w-4" />
            Generate HMAC-SHA256
          </Button>

          {genResult && (
            <div className="space-y-2 rounded-xl border border-white/10 bg-black/30 p-4 text-xs font-mono">
              <div className="flex items-center justify-between">
                <span className="text-slate-400">HMAC-SHA256 Tag</span>
                <CopyButton text={genResult.hmac_hex} />
              </div>
              <p className="text-cyan-300 break-all">{genResult.hmac_hex}</p>

              <div className="flex items-center justify-between pt-2">
                <span className="text-slate-400">Secret Key (Hex)</span>
                <CopyButton text={genResult.key_hex} />
              </div>
              <p className="text-violet-300 break-all">{genResult.key_hex}</p>
            </div>
          )}
        </Card>

        <Card className="space-y-4">
          <h2 className="text-sm font-semibold text-slate-200">
            2. Verify HMAC-SHA256 (Try changing the key or message to test failure)
          </h2>
          <Input
            label="Message"
            value={verifyMsg}
            onChange={(e) => setVerifyMsg(e.target.value)}
          />
          <Input
            label="Secret Key (Hex or Passphrase)"
            value={verifyKey}
            onChange={(e) => setVerifyKey(e.target.value)}
          />
          <Input
            label="Expected HMAC-SHA256"
            value={verifyTag}
            onChange={(e) => setVerifyTag(e.target.value)}
          />
          <Button variant="secondary" onClick={handleVerify}>
            Verify HMAC
          </Button>

          {verifyOut && (
            <div
              className={`flex items-center gap-2 rounded-xl border p-3 text-sm ${
                verifyOut.valid
                  ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
                  : "border-red-500/30 bg-red-500/10 text-red-300"
              }`}
            >
              {verifyOut.valid ? (
                <CheckCircle2 className="h-4 w-4" />
              ) : (
                <ShieldAlert className="h-4 w-4" />
              )}
              {verifyOut.message}
            </div>
          )}
        </Card>
      </div>
    </DashboardLayout>
  );
}
