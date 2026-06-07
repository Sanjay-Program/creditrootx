"use client";

import { useState, useEffect } from "react";
import { motion } from "framer-motion";
import { useAccount } from "wagmi";
import { ConnectButton } from "@rainbow-me/rainbowkit";
import { Sidebar } from "@/components/dashboard/DashboardPage";
import { api, CreditScore, ScoreHistoryEntry } from "@/lib/api";
import {
  AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid,
} from "recharts";

const TIER_COLOR: Record<string, string> = {
  "Exceptional": "#34d399",
  "Very Good":   "#60a5fa",
  "Good":        "#a78bfa",
  "Fair":        "#fbbf24",
  "Poor":        "#f87171",
};

export default function ScorePage() {
  const { address, isConnected } = useAccount();
  const [mounted,    setMounted]    = useState(false);
  const [creditData, setCreditData] = useState<CreditScore | null>(null);
  const [history,    setHistory]    = useState<ScoreHistoryEntry[]>([]);
  const [loading,    setLoading]    = useState(false);
  const [refreshing, setRefreshing] = useState(false);

  useEffect(() => { setMounted(true); }, []);

  useEffect(() => {
    if (!address) return;
    setLoading(true);
    Promise.all([
      api.getCreditScore(address).then(setCreditData),
      api.getScoreHistory(address, 12).then(setHistory),
    ])
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [address]);

  const handleRefresh = async () => {
    if (!address) return;
    setRefreshing(true);
    try {
      await api.refreshScore(address);
      const [score, hist] = await Promise.all([
        api.getCreditScore(address),
        api.getScoreHistory(address, 12),
      ]);
      setCreditData(score);
      setHistory(hist);
    } catch {}
    setRefreshing(false);
  };

  const score = creditData?.score ?? 500;
  const tier  = creditData?.tier  ?? "Fair";
  const tierColor = TIER_COLOR[tier] ?? "#a78bfa";

  const chartData = history.length > 0
    ? history.map(h => ({
        date:  new Date(h.recorded_at).toLocaleDateString("en-US", { month: "short", day: "numeric" }),
        score: h.score,
        delta: h.score_delta,
      })).reverse()
    : [{ date: "Now", score, delta: 0 }];

  const displayAddress = isConnected && address
    ? `${address.slice(0, 6)}...${address.slice(-4)}`
    : "Wallet Not Connected";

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
              <h1 className="text-2xl font-bold text-white">Credit Score Analysis</h1>
              <p className="text-sm mt-1 font-mono-data" style={{ color: "hsl(220,10%,50%)" }}>
                {displayAddress}
              </p>
            </div>
            <div className="flex items-center gap-3">
              <ConnectButton />
              {isConnected && (
                <button
                  onClick={handleRefresh}
                  disabled={refreshing}
                  className="btn-secondary py-2 px-4 text-sm disabled:opacity-50"
                >
                  {refreshing ? "Refreshing…" : "↻ Refresh Score"}
                </button>
              )}
            </div>
          </div>

          {/* Score Hero */}
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="glass-card p-8 flex flex-col sm:flex-row items-center gap-8"
          >
            {/* Circular score dial */}
            <div className="relative w-36 h-36 flex-shrink-0">
              <svg className="w-full h-full" viewBox="0 0 120 120">
                <circle cx="60" cy="60" r="54" fill="none" stroke="rgba(255,255,255,0.07)" strokeWidth="10" />
                <circle
                  cx="60" cy="60" r="54" fill="none"
                  stroke={tierColor}
                  strokeWidth="10"
                  strokeLinecap="round"
                  strokeDasharray={`${(score - 300) / 600 * 339.3} 339.3`}
                  transform="rotate(-90 60 60)"
                  style={{ transition: "stroke-dasharray 1s ease" }}
                />
              </svg>
              <div className="absolute inset-0 flex flex-col items-center justify-center">
                <div className="text-3xl font-black font-mono-data" style={{ color: tierColor }}>
                  {loading ? "…" : score}
                </div>
                <div className="text-xs mt-0.5" style={{ color: "hsl(220,10%,50%)" }}>/900</div>
              </div>
            </div>

            <div className="flex-1 space-y-4">
              <div>
                <div className="text-2xl font-bold text-white">{loading ? "Loading…" : tier}</div>
                <div className="text-sm mt-1" style={{ color: "hsl(220,10%,55%)" }}>
                  {creditData?.explanations?.[0]?.description || "Your on-chain credit identity"}
                </div>
              </div>
              <div className="flex flex-wrap gap-3">
                {[
                  { label: "Risk Band",      value: creditData?.risk_band ?? "C",                               color: "#60a5fa" },
                  { label: "Trust Score",    value: creditData ? `${Math.round(creditData.trust_score * 100)}%` : "—", color: "#34d399" },
                  { label: "Fraud Risk",     value: creditData ? `${(creditData.fraud_probability * 100).toFixed(1)}%` : "—", color: "#f472b6" },
                  { label: "Sybil Risk",     value: creditData ? `${(creditData.sybil_probability * 100).toFixed(1)}%` : "—", color: "#fbbf24" },
                ].map(s => (
                  <div key={s.label} className="px-3 py-1.5 rounded-lg text-xs" style={{ background: "rgba(255,255,255,0.05)", border: "1px solid rgba(255,255,255,0.08)" }}>
                    <span style={{ color: "hsl(220,10%,50%)" }}>{s.label}: </span>
                    <strong style={{ color: s.color }}>{s.value}</strong>
                  </div>
                ))}
              </div>
            </div>
          </motion.div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Score History Chart */}
            <motion.div
              initial={{ opacity: 0, y: 15 }}
              animate={{ opacity: 1, y: 0 }}
              className="glass-card p-6 space-y-4"
            >
              <h3 className="text-lg font-bold text-white">Score History</h3>
              {loading ? (
                <div className="h-48 animate-pulse rounded-lg" style={{ background: "rgba(255,255,255,0.05)" }} />
              ) : (
                <ResponsiveContainer width="100%" height={200}>
                  <AreaChart data={chartData} margin={{ top: 10, right: 10, left: -25, bottom: 0 }}>
                    <defs>
                      <linearGradient id="scoreGrad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%"  stopColor={tierColor} stopOpacity={0.3} />
                        <stop offset="95%" stopColor={tierColor} stopOpacity={0}   />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" />
                    <XAxis dataKey="date" tick={{ fill: "hsl(220,10%,45%)", fontSize: 11 }} axisLine={false} tickLine={false} />
                    <YAxis domain={[300, 900]} tick={{ fill: "hsl(220,10%,45%)", fontSize: 11 }} axisLine={false} tickLine={false} />
                    <Tooltip
                      contentStyle={{ background: "rgba(10,10,20,0.95)", border: "1px solid rgba(139,92,246,0.3)", borderRadius: 10, color: "#fff", fontSize: 12 }}
                      formatter={(v: any) => [v, "Score"]}
                    />
                    <Area dataKey="score" stroke={tierColor} strokeWidth={2} fill="url(#scoreGrad)" dot={{ r: 3, fill: tierColor }} />
                  </AreaChart>
                </ResponsiveContainer>
              )}
            </motion.div>

            {/* Score Components */}
            <motion.div
              initial={{ opacity: 0, y: 15 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 }}
              className="glass-card p-6 space-y-4"
            >
              <h3 className="text-lg font-bold text-white">Score Components</h3>
              {loading ? (
                <div className="space-y-3 animate-pulse">
                  {[1,2,3,4,5].map(i => <div key={i} className="h-8 rounded bg-white/5" />)}
                </div>
              ) : creditData ? (
                <div className="space-y-3">
                  {Object.entries({
                    "Repayment History":   { val: creditData.components.repayment_score,     weight: "35%" },
                    "Wallet Age":          { val: creditData.components.wallet_age_score,     weight: "20%" },
                    "DeFi Activity":       { val: creditData.components.defi_score,           weight: "18%" },
                    "Attestations":        { val: creditData.components.attestation_score,    weight: "15%" },
                    "AI Oracle":           { val: creditData.components.ai_oracle_score,      weight: "12%" },
                  }).map(([key, { val, weight }]) => (
                    <div key={key}>
                      <div className="flex justify-between text-xs mb-1">
                        <span style={{ color: "hsl(220,10%,55%)" }}>{key} <span style={{ color: "hsl(220,10%,40%)" }}>({weight})</span></span>
                        <span className="text-white font-mono-data font-bold">{val}/100</span>
                      </div>
                      <div className="h-2 rounded-full overflow-hidden" style={{ background: "rgba(255,255,255,0.07)" }}>
                        <div
                          className="h-full rounded-full transition-all duration-700"
                          style={{
                            width: `${val}%`,
                            background: val >= 70 ? "#34d399" : val >= 50 ? "#a78bfa" : "#f59e0b",
                          }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm" style={{ color: "hsl(220,10%,55%)" }}>
                  Connect wallet to load your score breakdown.
                </p>
              )}
            </motion.div>

            {/* AI Explanations */}
            {creditData?.explanations && creditData.explanations.length > 0 && (
              <motion.div
                initial={{ opacity: 0, y: 15 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.15 }}
                className="glass-card p-6 space-y-4 lg:col-span-2"
              >
                <h3 className="text-lg font-bold text-white">AI Score Explanations</h3>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  {creditData.explanations.map((e, i) => (
                    <div
                      key={i}
                      className="flex items-start gap-3 p-3 rounded-xl"
                      style={{ background: "rgba(255,255,255,0.04)", border: "1px solid rgba(255,255,255,0.06)" }}
                    >
                      <span className="text-lg">{e.direction === "positive" ? "✅" : "⚠️"}</span>
                      <div>
                        <div className="text-sm font-semibold text-white">{e.factor}</div>
                        <div className="text-xs mt-0.5" style={{ color: "hsl(220,10%,55%)" }}>{e.description}</div>
                        <div className="text-xs mt-1 font-mono-data" style={{ color: e.direction === "positive" ? "#34d399" : "#f87171" }}>
                          {e.direction === "positive" ? "+" : ""}{e.contribution} pts
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </motion.div>
            )}
          </div>
        </main>
      </div>
    </div>
  );
}
