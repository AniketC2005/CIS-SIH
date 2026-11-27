"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  Activity,
  CheckCircle2,
  FolderLock,
  Hash,
  KeyRound,
  Shield,
  ShieldCheck,
  TrendingUp,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { DashboardLayout } from "@/components/layout/DashboardLayout";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { dashboardApi } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import type {
  ActivityLog,
  AlgoDistributionPoint,
  ChartDataPoint,
  DashboardStats,
} from "@/types";

const PIE_COLORS = ["#2563EB", "#06B6D4", "#7C3AED", "#10B981", "#F59E0B"];

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [activity, setActivity] = useState<ActivityLog[]>([]);
  const [chartData, setChartData] = useState<ChartDataPoint[]>([]);
  const [algoData, setAlgoData] = useState<AlgoDistributionPoint[]>([]);

  useEffect(() => {
    Promise.all([
      dashboardApi.getStats(),
      dashboardApi.getActivity(),
      dashboardApi.getOperationsChart(),
      dashboardApi.getAlgorithmDistribution(),
    ])
      .then(([s, a, c, d]) => {
        setStats(s);
        setActivity(a);
        setChartData(c);
        setAlgoData(d);
      })
      .catch(() => {});
  }, []);

  const cards = [
    { label: "Encrypted Files", value: stats?.total_files ?? 0, icon: FolderLock },
    { label: "Crypto Operations", value: stats?.total_operations ?? 0, icon: TrendingUp },
    { label: "Algorithms Used", value: stats?.algorithms_used ?? 0, icon: Shield },
    { label: "Audit Events", value: stats?.recent_activity_count ?? 0, icon: CheckCircle2 },
  ];

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold gradient-text">Security Dashboard</h1>
            <p className="text-sm text-slate-400">
              Real-time telemetry from Flask SQLite &amp; cryptographic services
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link
              href="/tools/vault"
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-cyan-500 px-4 py-2 text-xs font-semibold text-white"
            >
              <FolderLock className="h-4 w-4" />
              Open Vault &amp; ESE Demo
            </Link>
            <Link
              href="/tools/hash"
              className="inline-flex items-center gap-2 rounded-xl border border-white/10 bg-white/5 px-3.5 py-2 text-xs text-slate-200 hover:bg-white/10"
            >
              <Hash className="h-4 w-4" />
              Hash Tool
            </Link>
            <Link
              href="/tools/hmac"
              className="inline-flex items-center gap-2 rounded-xl border border-white/10 bg-white/5 px-3.5 py-2 text-xs text-slate-200 hover:bg-white/10"
            >
              <ShieldCheck className="h-4 w-4" />
              HMAC Tool
            </Link>
            <Link
              href="/tools/keygen"
              className="inline-flex items-center gap-2 rounded-xl border border-white/10 bg-white/5 px-3.5 py-2 text-xs text-slate-200 hover:bg-white/10"
            >
              <KeyRound className="h-4 w-4" />
              Key Gen
            </Link>
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {cards.map((c) => {
            const Icon = c.icon;
            return (
              <Card key={c.label} className="p-5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium text-slate-400">{c.label}</span>
                  <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-500/15 text-cyan-400">
                    <Icon className="h-4 w-4" />
                  </div>
                </div>
                <p className="mt-3 text-3xl font-bold text-slate-100">{c.value}</p>
              </Card>
            );
          })}
        </div>

        <div className="grid gap-6 lg:grid-cols-5">
          <Card className="lg:col-span-3">
            <h2 className="mb-4 text-sm font-semibold text-slate-200">
              Cryptographic Operations (Last 7 Days)
            </h2>
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={chartData}>
                  <defs>
                    <linearGradient id="opsGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#06B6D4" stopOpacity={0.4} />
                      <stop offset="95%" stopColor="#06B6D4" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <XAxis dataKey="date" stroke="#64748b" fontSize={11} />
                  <YAxis stroke="#64748b" fontSize={11} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#0f172a",
                      border: "1px solid rgba(255,255,255,0.1)",
                      borderRadius: "12px",
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="operations"
                    stroke="#06B6D4"
                    fillOpacity={1}
                    fill="url(#opsGrad)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </Card>

          <Card className="lg:col-span-2">
            <h2 className="mb-4 text-sm font-semibold text-slate-200">Algorithm Distribution</h2>
            <div className="h-64 w-full">
              {algoData.length === 0 ? (
                <div className="flex h-full items-center justify-center text-xs text-slate-500">
                  Run crypto operations or upload files to populate chart.
                </div>
              ) : (
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={algoData}
                      dataKey="value"
                      nameKey="name"
                      cx="50%"
                      cy="50%"
                      innerRadius={50}
                      outerRadius={80}
                      paddingAngle={4}
                    >
                      {algoData.map((_, i) => (
                        <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#0f172a",
                        border: "1px solid rgba(255,255,255,0.1)",
                        borderRadius: "12px",
                      }}
                    />
                  </PieChart>
                </ResponsiveContainer>
              )}
            </div>
          </Card>
        </div>

        <Card>
          <div className="mb-4 flex items-center gap-2">
            <Activity className="h-4 w-4 text-cyan-400" />
            <h2 className="text-sm font-semibold text-slate-200">Recent Security Audit Log</h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-white/10 text-slate-400">
                  <th className="py-2.5 pr-4">Action</th>
                  <th className="py-2.5 pr-4">Algorithm</th>
                  <th className="py-2.5 pr-4">Details</th>
                  <th className="py-2.5 pr-4">Status</th>
                  <th className="py-2.5">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/5">
                {activity.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="py-6 text-center text-slate-500">
                      No audit events recorded yet.
                    </td>
                  </tr>
                ) : (
                  activity.map((row) => (
                    <tr key={row.id} className="text-slate-300">
                      <td className="py-2.5 pr-4 font-mono text-cyan-300">{row.action}</td>
                      <td className="py-2.5 pr-4">{row.algorithm || "—"}</td>
                      <td className="py-2.5 pr-4 max-w-md truncate">{row.details}</td>
                      <td className="py-2.5 pr-4">
                        <Badge variant={row.status === "success" ? "success" : "danger"}>
                          {row.status}
                        </Badge>
                      </td>
                      <td className="py-2.5 text-slate-400">{formatDate(row.timestamp)}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </Card>
      </div>
    </DashboardLayout>
  );
}
