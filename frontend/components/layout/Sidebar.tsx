"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  FolderLock,
  Hash,
  KeyRound,
  LayoutDashboard,
  LogOut,
  Shield,
  ShieldCheck,
} from "lucide-react";
import { useAuth } from "@/hooks/useAuth";
import { cn } from "@/lib/utils";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/tools/vault", label: "Secure Vault & ESE", icon: FolderLock },
  { href: "/tools/hash", label: "Message Digest (P1)", icon: Hash },
  { href: "/tools/hmac", label: "HMAC-SHA256 (P2)", icon: ShieldCheck },
  { href: "/tools/keygen", label: "Key Generator", icon: KeyRound },
];

export function Sidebar() {
  const pathname = usePathname();
  const { user, logout } = useAuth();

  return (
    <aside className="flex w-64 shrink-0 flex-col border-r border-white/10 bg-navy-950/80 backdrop-blur-xl p-4">
      <Link href="/dashboard" className="mb-8 flex items-center gap-2.5 px-2">
        <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-blue-600 to-cyan-500 shadow-lg shadow-blue-500/25">
          <Shield className="h-5 w-5 text-white" />
        </div>
        <div>
          <span className="text-lg font-bold tracking-tight gradient-text">SecureVault</span>
          <p className="text-[10px] uppercase tracking-widest text-slate-500">CIS Crypto Suite</p>
        </div>
      </Link>

      <nav className="flex-1 space-y-1">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = pathname === item.href;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-all",
                active
                  ? "bg-gradient-to-r from-blue-600/20 to-cyan-500/10 text-cyan-300 border border-blue-500/30"
                  : "text-slate-400 hover:bg-white/5 hover:text-slate-100"
              )}
            >
              <Icon className="h-4 w-4" />
              {item.label}
            </Link>
          );
        })}
      </nav>

      <div className="mt-auto border-t border-white/10 pt-4">
        {user && (
          <div className="mb-3 rounded-xl bg-white/[0.03] p-3">
            <p className="text-sm font-medium text-slate-200">{user.username}</p>
            <p className="truncate text-xs text-slate-400">{user.email}</p>
          </div>
        )}
        <button
          type="button"
          onClick={logout}
          className="flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-sm text-slate-400 hover:bg-red-500/10 hover:text-red-300 transition-colors"
        >
          <LogOut className="h-4 w-4" />
          Sign out
        </button>
      </div>
    </aside>
  );
}
