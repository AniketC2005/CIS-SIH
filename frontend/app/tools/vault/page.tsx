"use client";

import { useCallback, useEffect, useState } from "react";
import {
  CheckCircle2,
  Download,
  FileCheck2,
  FolderLock,
  Lock,
  ShieldAlert,
  ShieldCheck,
  Trash2,
  Upload,
} from "lucide-react";
import { DashboardLayout } from "@/components/layout/DashboardLayout";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { CopyButton } from "@/components/ui/copy-button";
import { filesApi } from "@/lib/api";
import { formatBytes, formatDate, truncateHash } from "@/lib/utils";
import type { FileRecord, FileVerificationReport } from "@/types";

export default function VaultEsePage() {
  const [files, setFiles] = useState<FileRecord[]>([]);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [verifyingId, setVerifyingId] = useState<number | null>(null);
  const [downloadingId, setDownloadingId] = useState<number | null>(null);
  const [report, setReport] = useState<FileVerificationReport | null>(null);
  const [statusMsg, setStatusMsg] = useState<{ type: "ok" | "err"; text: string } | null>(null);

  const loadFiles = useCallback(async () => {
    try {
      const list = await filesApi.list();
      setFiles(list);
    } catch {
      setStatusMsg({ type: "err", text: "Failed to load vault files." });
    }
  }, []);

  useEffect(() => {
    loadFiles();
  }, [loadFiles]);

  const handleUpload = async () => {
    if (!selectedFile) return;
    setUploading(true);
    setStatusMsg(null);
    try {
      const res = await filesApi.upload(selectedFile);
      setStatusMsg({ type: "ok", text: res.message });
      setSelectedFile(null);
      await loadFiles();
      // Automatically run verification to populate the ESE Demonstration panel
      const verifyData = await filesApi.verify(res.file.id);
      setReport(verifyData);
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { error?: string } } })?.response?.data?.error ||
        "Upload failed.";
      setStatusMsg({ type: "err", text: msg });
    } finally {
      setUploading(false);
    }
  };

  const handleVerify = async (fileId: number) => {
    setVerifyingId(fileId);
    setStatusMsg(null);
    try {
      const data = await filesApi.verify(fileId);
      setReport(data);
      setStatusMsg({
        type: "ok",
        text: `Cryptographic verification passed for ${data.original_name}.`,
      });
    } catch (err: unknown) {
      const errData = (err as { response?: { data?: FileVerificationReport } })?.response?.data;
      if (errData) setReport(errData);
      setStatusMsg({
        type: "err",
        text: errData?.error || "Verification failed — possible tampering detected!",
      });
    } finally {
      setVerifyingId(null);
    }
  };

  const handleDownload = async (file: FileRecord) => {
    setDownloadingId(file.id);
    setStatusMsg(null);
    try {
      const headers = await filesApi.download(file.id, file.original_name);
      setStatusMsg({
        type: "ok",
        text: `Downloaded '${file.original_name}' (HMAC Verified: ${headers.hmacVerified}, SHA-256 Verified: ${headers.sha256Verified}).`,
      });
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { error?: string } } })?.response?.data?.error ||
        "Download rejected due to cryptographic verification failure.";
      setStatusMsg({ type: "err", text: msg });
    } finally {
      setDownloadingId(null);
    }
  };

  const handleDelete = async (fileId: number) => {
    try {
      await filesApi.remove(fileId);
      if (report?.file_id === fileId) setReport(null);
      await loadFiles();
    } catch {
      setStatusMsg({ type: "err", text: "Failed to delete file." });
    }
  };

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold gradient-text">
            Secure File Vault &amp; ESE Cryptographic Demonstration
          </h1>
          <p className="text-sm text-slate-400">
            Upload → SHA-256/MD5/SHA-1 Digest → AES-256-GCM Encrypt → HMAC-SHA256 Sign → Verify &amp; Download
          </p>
        </div>

        {statusMsg && (
          <div
            className={`rounded-xl border px-4 py-3 text-sm ${
              statusMsg.type === "ok"
                ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
                : "border-red-500/30 bg-red-500/10 text-red-300"
            }`}
          >
            {statusMsg.text}
          </div>
        )}

        {/* Upload & Encrypt Card */}
        <Card>
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-500/15 text-cyan-400">
                <Upload className="h-5 w-5" />
              </div>
              <div>
                <h2 className="text-sm font-semibold text-slate-100">
                  Upload &amp; Encrypt File (AES-256-GCM + HMAC-SHA256)
                </h2>
                <p className="text-xs text-slate-400">
                  Generates a unique 256-bit DEK &amp; 96-bit nonce; plaintext keys are never stored.
                </p>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-3">
              <input
                type="file"
                onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
                className="text-xs text-slate-300 file:mr-3 file:rounded-xl file:border-0 file:bg-white/10 file:px-3 file:py-2 file:text-xs file:font-medium file:text-slate-200 hover:file:bg-white/15"
              />
              <Button onClick={handleUpload} disabled={!selectedFile} isLoading={uploading}>
                <Lock className="h-4 w-4" />
                Encrypt &amp; Store
              </Button>
            </div>
          </div>
        </Card>

        {/* Encrypted Files Table */}
        <Card>
          <div className="mb-4 flex items-center gap-2">
            <FolderLock className="h-4 w-4 text-cyan-400" />
            <h2 className="text-sm font-semibold text-slate-200">Your Encrypted Vault Files</h2>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-white/10 text-slate-400">
                  <th className="py-2.5 pr-4">Original File</th>
                  <th className="py-2.5 pr-4">Cipher</th>
                  <th className="py-2.5 pr-4">Size</th>
                  <th className="py-2.5 pr-4">SHA-256</th>
                  <th className="py-2.5 pr-4">Created</th>
                  <th className="py-2.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/5">
                {files.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="py-6 text-center text-slate-500">
                      No encrypted files yet. Upload a file above to begin.
                    </td>
                  </tr>
                ) : (
                  files.map((f) => (
                    <tr key={f.id} className="text-slate-300 hover:bg-white/[0.02] transition-colors">
                      <td
                        className="py-3.5 pr-4 font-medium text-slate-100 max-w-[240px] truncate"
                        title={f.original_name}
                      >
                        {f.original_name}
                      </td>
                      <td className="py-3.5 pr-4 whitespace-nowrap">
                        <Badge variant="info">{f.algorithm}</Badge>
                      </td>
                      <td className="py-3.5 pr-4 whitespace-nowrap tabular-nums">
                        {formatBytes(f.file_size)}
                      </td>
                      <td className="py-3.5 pr-4 whitespace-nowrap font-mono text-slate-400">
                        {truncateHash(f.sha256_hash, 10, 8)}
                      </td>
                      <td className="py-3.5 pr-4 whitespace-nowrap text-slate-400">
                        {formatDate(f.created_at)}
                      </td>
                      <td className="py-3.5 whitespace-nowrap text-right">
                        <div className="inline-flex items-center justify-end gap-2">
                          <Button
                            size="sm"
                            variant="secondary"
                            isLoading={verifyingId === f.id}
                            onClick={() => handleVerify(f.id)}
                          >
                            <FileCheck2 className="h-3.5 w-3.5" />
                            Verify / ESE Inspect
                          </Button>
                          <Button
                            size="sm"
                            isLoading={downloadingId === f.id}
                            onClick={() => handleDownload(f)}
                          >
                            <Download className="h-3.5 w-3.5" />
                            Decrypt &amp; Download
                          </Button>
                          <Button
                            size="sm"
                            variant="danger"
                            onClick={() => handleDelete(f.id)}
                            title="Delete file"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </Button>
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </Card>

        {/* Dedicated ESE Demonstration Interface */}
        <Card className="border-cyan-500/30">
          <div className="mb-4 flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <ShieldCheck className="h-5 w-5 text-cyan-400" />
              <div>
                <h2 className="text-base font-semibold text-slate-100">
                  ESE Live Cryptographic Demonstration Panel
                </h2>
                <p className="text-xs text-slate-400">
                  Click &ldquo;Verify / ESE Inspect&rdquo; on any file to inspect real backend verification outputs.
                </p>
              </div>
            </div>
            {report && (
              <Badge variant={report.success ? "success" : "danger"}>
                {report.success ? "ALL CHECKS PASSED" : "VERIFICATION FAILED"}
              </Badge>
            )}
          </div>

          {!report ? (
            <div className="rounded-xl border border-dashed border-white/10 p-8 text-center text-sm text-slate-500">
              Upload a file or click <strong>Verify / ESE Inspect</strong> to display live SHA digests,
              AES-256-GCM details, HMAC-SHA256 verification, and final integrity status.
            </div>
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              <div className="rounded-xl bg-white/[0.03] p-4 space-y-2">
                <p className="text-xs uppercase tracking-wider text-slate-400">1. Original File Name</p>
                <p className="font-mono text-sm text-slate-100">{report.original_name}</p>
                <p className="text-xs text-slate-400">Plaintext Size: {formatBytes(report.file_size)}</p>
              </div>

              <div className="rounded-xl bg-white/[0.03] p-4 space-y-2">
                <p className="text-xs uppercase tracking-wider text-slate-400">3. Encrypted File Details</p>
                <p className="font-mono text-xs text-cyan-300 break-all">
                  Stored: {report.encrypted_details?.stored_filename}
                </p>
                <p className="text-xs text-slate-300">
                  Cipher: <strong>{report.encrypted_details?.algorithm}</strong> • Encrypted Size:{" "}
                  {formatBytes(report.encrypted_details?.encrypted_size || 0)}
                </p>
                <p className="font-mono text-[11px] text-slate-400 break-all">
                  Nonce (Base64): {report.encrypted_details?.nonce_b64}
                </p>
              </div>

              <div className="rounded-xl bg-white/[0.03] p-4 space-y-2 md:col-span-2">
                <div className="flex items-center justify-between">
                  <p className="text-xs uppercase tracking-wider text-slate-400">
                    2. Original &amp; Recalculated Message Digests (Practical 1)
                  </p>
                </div>
                {report.digests && (
                  <div className="space-y-2 text-xs font-mono">
                    <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-black/25 p-2.5">
                      <div>
                        <span className="text-cyan-300 font-semibold">SHA-256 (Primary Security): </span>
                        <span className="text-slate-200 break-all">{report.digests.sha256.original}</span>
                      </div>
                      <CopyButton text={report.digests.sha256.original} />
                    </div>
                    <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-black/20 p-2.5">
                      <div>
                        <span className="text-amber-300 font-semibold">SHA-1 (Educational): </span>
                        <span className="text-slate-300 break-all">{report.digests.sha1.original}</span>
                      </div>
                      <CopyButton text={report.digests.sha1.original} />
                    </div>
                    <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-black/20 p-2.5">
                      <div>
                        <span className="text-rose-300 font-semibold">MD5 (Educational): </span>
                        <span className="text-slate-300 break-all">{report.digests.md5.original}</span>
                      </div>
                      <CopyButton text={report.digests.md5.original} />
                    </div>
                  </div>
                )}
              </div>

              <div className="rounded-xl bg-white/[0.03] p-4 space-y-2 md:col-span-2">
                <div className="flex items-center justify-between">
                  <p className="text-xs uppercase tracking-wider text-slate-400">
                    4. HMAC-SHA256 Metadata Tag (Practical 2)
                  </p>
                  {report.metadata_hmac && <CopyButton text={report.metadata_hmac} />}
                </div>
                <p className="font-mono text-xs text-violet-300 break-all">
                  {report.metadata_hmac || "—"}
                </p>
              </div>

              <div className="rounded-xl bg-white/[0.03] p-4 flex items-center justify-between">
                <div>
                  <p className="text-xs uppercase tracking-wider text-slate-400">
                    5. HMAC Verification Result
                  </p>
                  <p className="mt-1 text-sm font-medium text-slate-200">
                    {report.hmac_verified ? "Authenticated (hmac.compare_digest)" : "HMAC Mismatch"}
                  </p>
                </div>
                {report.hmac_verified ? (
                  <CheckCircle2 className="h-6 w-6 text-emerald-400" />
                ) : (
                  <ShieldAlert className="h-6 w-6 text-red-400" />
                )}
              </div>

              <div className="rounded-xl bg-white/[0.03] p-4 flex items-center justify-between">
                <div>
                  <p className="text-xs uppercase tracking-wider text-slate-400">
                    6 &amp; 7. Decryption &amp; Final Integrity Verification
                  </p>
                  <p className="mt-1 text-sm font-medium text-slate-200">
                    AES-GCM Tag: {report.gcm_tag_verified ? "Valid" : "Invalid"} • SHA-256:{" "}
                    {report.sha256_verified ? "Matched" : "Mismatch"}
                  </p>
                </div>
                {report.gcm_tag_verified && report.sha256_verified ? (
                  <CheckCircle2 className="h-6 w-6 text-emerald-400" />
                ) : (
                  <ShieldAlert className="h-6 w-6 text-red-400" />
                )}
              </div>
            </div>
          )}
        </Card>
      </div>
    </DashboardLayout>
  );
}
