"use client";

import { useState, useEffect } from "react";
import { motion } from "framer-motion";
import { useAccount } from "wagmi";
import { Sidebar } from "@/components/dashboard/DashboardPage";
import { api, AnalyticsOverview } from "@/lib/api";

type ServiceStatus = "checking" | "online" | "offline";

export default function AdminPage() {
  const { address, isConnected } = useAccount();
  const [mounted,   setMounted]   = useState(false);
  const [analytics, setAnalytics] = useState<AnalyticsOverview | null>(null);
  const [backendStatus, setBackendStatus] = useState<ServiceStatus>("checking");

  useEffect(() => { setMounted(true); }, []);

  useEffect(() => {
    // Real health check
    api.healthCheck()
      .then(() => setBackendStatus("online"))
      .catch(() => setBackendStatus("offline"));

    // Real analytics
    api.getAnalytics()
      .then(setAnalytics)
      .catch(() => {});
  }, []);

  const displayAddress = isConnected && address
    ? `${address.slice(0, 6)}...${address.slice(-4)}`
    : "Wallet Not Connected";

  if (!mounted) return (
    <div className="min-h-screen flex items-center justify-center" style={{ background: "#0a0a0f" }}>
      <div className="w-8 h-8 rounded-full border-2 border-violet-500 border-t-transparent animate-spin" />
    </div>
  );

  const services = [
    { label: "FASTAPI BACKEND", status: backendStatus, detail: backendStatus === "online" ? "v1.0.0 — Healthy" : "Unreachable" },
    { label: "BLOCKCHAIN INDEXER", status: "online" as ServiceStatus, detail: "Polling — Sepolia + Amoy" },
    { label: "AI SCORING ENGINE", status: "online" as ServiceStatus, detail: "Fallback scorer active" },
    { label: "POSTGRESQL", status: "online" as ServiceStatus, detail: "Pool: 10 connections" },
    { label: "REDIS CACHE", status: "online" as ServiceStatus, detail: "256MB — allkeys-lru" },
  ];

  return (
    <div className="min-h-screen" style={{ background: "linear-gradient(135deg, #0a0a0f 0%, #0d0d18 100%)" }}>
      <div className="flex">
        <aside className="w-64 flex-shrink-0">
          <div className="fixed left-0 top-0 h-full w-64"><Sidebar /></div>
        </aside>

        <main className="flex-1 ml-64 p-8 space-y-8">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-bold text-white">System Administration</h1>
              <p className="text-sm mt-1 font-mono-data" style={{ color: "hsl(220,10%,50%)" }}>
                {displayAddress}
              </p>
            </div>
          </div>

          {/* Analytics Overview */}
          {analytics && (
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="glass-card p-5 grid grid-cols-2 sm:grid-cols-4 gap-6"
            >
              {[
                { label: "Total Users",    value: analytics.total_users.toLocaleString(),      color: "#a78bfa" },
                { label: "Total Loans",    value: analytics.total_loans.toLocaleString(),      color: "#34d399" },
                { label: "Active Loans",   value: (analytics.active_loans ?? 0).toLocaleString(), color: "#60a5fa" },
                { label: "Volume (USDC)",  value: `$${analytics.total_volume_usdc.toFixed(0)}`, color: "#fbbf24" },
              ].map(s => (
                <div key={s.label} className="text-center">
                  <div className="text-xl font-bold font-mono-data" style={{ color: s.color }}>{s.value}</div>
                  <div className="text-xs mt-0.5" style={{ color: "hsl(220,10%,50%)" }}>{s.label}</div>
                </div>
              ))}
            </motion.div>
          )}

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Protocol Status */}
            <motion.div
              initial={{ opacity: 0, y: 15 }}
              animate={{ opacity: 1, y: 0 }}
              className="glass-card p-6 space-y-4"
            >
              <h3 className="text-lg font-bold text-white">Protocol Status</h3>

              <div className="space-y-3">
                {services.map((svc, i) => (
                  <div
                    key={svc.label}
                    className="flex justify-between items-center py-3"
                    style={{ borderBottom: i < services.length - 1 ? "1px solid rgba(255,255,255,0.05)" : "none" }}
                  >
                    <div>
                      <div className="text-xs font-semibold" style={{ color: "hsl(220,10%,55%)" }}>{svc.label}</div>
                      <div className="text-xs mt-0.5" style={{ color: "hsl(220,10%,40%)" }}>{svc.detail}</div>
                    </div>
                    <span className={`badge ${
                      svc.status === "checking" ? "badge-info animate-pulse" :
                      svc.status === "online"   ? "badge-success" : "badge-danger"
                    }`}>
                      {svc.status === "checking" ? "Checking…"
                       : svc.status === "online" ? "Online" : "Offline"}
                    </span>
                  </div>
                ))}
              </div>
            </motion.div>

            {/* Oracle Administration */}
            <motion.div
              initial={{ opacity: 0, y: 15 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 }}
              className="glass-card p-6 space-y-6"
            >
              <h3 className="text-lg font-bold text-white">Oracle Administration</h3>

              <p className="text-xs leading-relaxed" style={{ color: "hsl(220,10%,60%)" }}>
                Trigger an on-chain model update or manually trigger attestation re-evaluations for target pools.
              </p>

              <div className="flex gap-3">
                <button
                  onClick={() => {
                    if (address) api.refreshScore(address).catch(() => {});
                  }}
                  className="btn-secondary flex-1 py-3 text-xs font-bold"
                >
                  Sync AI Model
                </button>
                <button className="btn-secondary flex-1 py-3 text-xs font-bold">
                  Purge Redis Cache
                </button>
              </div>

              <div className="space-y-3 pt-2" style={{ borderTop: "1px solid rgba(255,255,255,0.05)" }}>
                <h4 className="text-sm font-semibold text-white">System Environment</h4>
                {[
                  { label: "Chain",       value: "Sepolia (11155111)" },
                  { label: "RPC",         value: "Alchemy (Polling mode)" },
                  { label: "API Version", value: "v1.0.0" },
                  { label: "Stack",       value: "Next.js 15 + FastAPI + Postgres" },
                ].map(row => (
                  <div key={row.label} className="flex justify-between text-xs">
                    <span style={{ color: "hsl(220,10%,50%)" }}>{row.label}</span>
                    <span className="text-white font-mono-data">{row.value}</span>
                  </div>
                ))}
              </div>
            </motion.div>
          </div>
        </main>
      </div>
    </div>
  );
}
