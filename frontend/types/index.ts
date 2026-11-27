export interface User {
  id: number;
  username: string;
  email: string;
  created_at: string;
  last_login: string | null;
  is_active: boolean;
}

export interface FileRecord {
  id: number;
  user_id: number;
  filename: string;
  original_name: string;
  mime_type: string;
  file_size: number;
  encrypted_size: number;
  algorithm: string;
  sha256_hash: string;
  md5_hash: string;
  sha1_hash: string;
  metadata_hmac: string;
  created_at: string;
}

export interface FileVerificationReport {
  success: boolean;
  file_id: number;
  original_name: string;
  file_size: number;
  encrypted_details: {
    stored_filename: string;
    algorithm: string;
    encrypted_size: number;
    nonce_b64: string;
    created_at: string;
  };
  metadata_hmac: string;
  hmac_verified: boolean;
  gcm_tag_verified: boolean;
  sha256_verified: boolean;
  digests: {
    sha256: { original: string; calculated: string; match: boolean; security_role: string };
    md5: { original: string; calculated: string; match: boolean; security_role: string };
    sha1: { original: string; calculated: string; match: boolean; security_role: string };
  };
  error?: string;
}

export interface HashResult {
  algorithm: string;
  hash: string;
  hex_digest: string;
  length: number;
  security: string;
  timestamp: string;
}

export interface HMACResult {
  hmac_hex: string;
  key_hex: string;
  algorithm: string;
  message_preview: string;
}

export interface ActivityLog {
  id: number;
  action: string;
  algorithm: string | null;
  details: string;
  ip_address: string | null;
  status: "success" | "failure";
  timestamp: string;
}

export interface DashboardStats {
  total_files: number;
  total_operations: number;
  algorithms_used: number;
  recent_activity_count: number;
}

export interface ChartDataPoint {
  date: string;
  operations: number;
  encryptions: number;
  hashes: number;
}

export interface AlgoDistributionPoint {
  name: string;
  value: number;
}
