"use client";

import { useState, useEffect } from "react";
import { motion } from "framer-motion";
import { useAccount } from "wagmi";
import { Sidebar } from "@/components/dashboard/DashboardPage";
import { api, PoolStats } from "@/lib/api";

export default function LendPage() {
  const { address, isConnected } = useAccount();
  const [mounted,   setMounted]   = useState(false);
  const [poolStats, setPoolStats] = useState<PoolStats | null>(null);
  const [loading,   setLoading]   = useState(true);

  useEffect(() => { setMounted(true); }, []);

  useEffect(() => {
    api.getPoolStats()
      .then(setPoolStats)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const displayAddress = isConnected && address
    ? `${address.slice(0, 6)}...${address.slice(-4)}`
    : "Wallet Not Connected";

  const pools = [
    {
      name:  "Sovereign Vault (Low Risk)",
      tvl:   poolStats ? `$${(poolStats.total_value_locked_usdc * 0.6 / 1000).toFixed(0)}k` : "—",
      apy:   "6.2%",
      risk:  "Low",
      desc:  "Top-tier borrowers (750+ score), minimal default risk.",
      color: "#34d399",
      min_score: 750,
    },
    {
      name:  "Market Yield Pool (Medium Risk)",
      tvl:   poolStats ? `$${(poolStats.total_value_locked_usdc * 0.3 / 1000).toFixed(0)}k` : "—",
      apy:   poolStats ? `${poolStats.average_apy_pct.toFixed(1)}%` : "9.5%",
      risk:  "Medium",
      desc:  "Mid-tier borrowers (600–750 score), optimized risk/yield.",
      color: "#60a5fa",
      min_score: 600,
    },
    {
      name:  "Opportunity Pool (High Risk)",
      tvl:   poolStats ? `$${(poolStats.total_value_locked_usdc * 0.1 / 1000).toFixed(0)}k` : "—",
      apy:   "14.8%",
      risk:  "High",
      desc:  "Emerging borrowers (under 600 score), maximum yield.",
      color: "#f472b6",
      min_score: 300,
    },
  ];

  if (!mounted) return (
    <div className="min-h-screen flex items-center justify-center" style={{ background: "#0a0a0f" }}>
      <div className="w-8 h-8 rounded-full border-2 border-violet-500 border-t-transparent animate-spin" />
    </div>
  );

  return (
    <div className="min-h-screen" style={{ background: "linear-gradient(135deg, #0a0a0f 0%, #0d0d18 100%)" }}>
      <div className="flex">
        <aside className="w-64 flex-shrink-0">
          <div className="fixed left-0 top-0 h-full w-64"><Sidebar /></div>
        </aside>

        <main className="flex-1 ml-64 p-8 space-y-8">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-bold text-white">Lending Risk Pools</h1>
              <p className="text-sm mt-1 font-mono-data" style={{ color: "hsl(220,10%,50%)" }}>
                {displayAddress}
              </p>
            </div>
          </div>

          {/* Protocol Stats Banner */}
          {poolStats && (
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="glass-card p-5 grid grid-cols-2 sm:grid-cols-4 gap-6"
            >
              {[
                { label: "Total TVL",       value: `$${(poolStats.total_value_locked_usdc / 1000).toFixed(0)}k`, color: "#a78bfa" },
                { label: "Total Borrowed",  value: `$${(poolStats.total_borrowed_usdc / 1000).toFixed(0)}k`,      color: "#34d399" },
                { label: "Utilization",     value: `${poolStats.utilization_rate_pct}%`,                          color: "#60a5fa" },
                { label: "Active Loans",    value: poolStats.active_loans.toString(),                             color: "#fbbf24" },
              ].map(s => (
                <div key={s.label} className="text-center">
                  <div className="text-xl font-bold font-mono-data" style={{ color: s.color }}>{s.value}</div>
                  <div className="text-xs mt-0.5" style={{ color: "hsl(220,10%,50%)" }}>{s.label}</div>
                </div>
              ))}
            </motion.div>
          )}

          {/* Pool Cards */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {pools.map((p, idx) => (
              <motion.div
                key={p.name}
                initial={{ opacity: 0, y: 15 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: idx * 0.08 }}
                className="glass-card p-6 flex flex-col justify-between space-y-4"
              >
                <div>
                  <div className="flex justify-between items-center mb-3">
                    <span className={`badge ${p.risk === "Low" ? "badge-success" : p.risk === "Medium" ? "badge-info" : "badge-danger"}`}>
                      {p.risk} Risk
                    </span>
                    <span className="text-xl font-bold font-mono-data" style={{ color: p.color }}>
                      {loading ? "—" : p.apy} APY
                    </span>
                  </div>
                  <h3 className="text-base font-bold text-white mb-2">{p.name}</h3>
                  <p className="text-xs leading-relaxed" style={{ color: "hsl(220,10%,60%)" }}>{p.desc}</p>
                  <div className="mt-3 text-xs" style={{ color: "hsl(220,10%,50%)" }}>
                    Min Credit Score: <span className="font-bold text-white">{p.min_score}+</span>
                  </div>
                </div>

                <div className="space-y-4">
                  <div className="flex justify-between text-xs font-mono-data" style={{ color: "hsl(220,10%,50%)" }}>
                    <span>Pool TVL</span>
                    <span className="text-white font-semibold">{loading ? "Loading…" : p.tvl}</span>
                  </div>
                  <button className="btn-primary w-full py-2.5 text-xs font-bold">
                    Supply Liquidity
                  </button>
                </div>
              </motion.div>
            ))}
          </div>
        </main>
      </div>
    </div>
  );
}
