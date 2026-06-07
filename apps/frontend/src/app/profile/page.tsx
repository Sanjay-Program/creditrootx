"use client";

import { useState, useEffect } from "react";
import { motion } from "framer-motion";
import { useAccount } from "wagmi";
import { ConnectButton } from "@rainbow-me/rainbowkit";
import { Sidebar } from "@/components/dashboard/DashboardPage";
import { useAuth } from "@/contexts/AuthContext";
import { api, CreditScore } from "@/lib/api";

export default function ProfilePage() {
  const { address, isConnected }              = useAccount();
  const { user, isAuthenticated, login, isLoading } = useAuth();
  const [mounted,    setMounted]              = useState(false);
  const [creditData, setCreditData]           = useState<CreditScore | null>(null);
  const [scoreLoading, setScoreLoading]       = useState(false);

  useEffect(() => { setMounted(true); }, []);

  useEffect(() => {
    if (!address) return;
    setScoreLoading(true);
    api.getCreditScore(address)
      .then(setCreditData)
      .catch(() => {})
      .finally(() => setScoreLoading(false));
  }, [address]);

  const displayAddress = isConnected && address
    ? `${address.slice(0, 6)}...${address.slice(-4)}`
    : "Wallet Not Connected";

  const createdDate = user?.created_at
    ? new Date(user.created_at).toLocaleDateString("en-US", { year: "numeric", month: "long", day: "numeric" })
    : "—";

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
              <h1 className="text-2xl font-bold text-white">Borrower Profile</h1>
              <p className="text-sm mt-1 font-mono-data" style={{ color: "hsl(220,10%,50%)" }}>
                {displayAddress}
              </p>
            </div>
            <div className="flex items-center gap-3">
              <ConnectButton />
            </div>
          </div>

          {/* Not signed in prompt */}
          {isConnected && !isAuthenticated && (
            <motion.div
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              className="glass-card p-6 text-center space-y-4"
            >
              <div className="text-4xl">🔐</div>
              <h3 className="text-lg font-bold text-white">Sign in to view your profile</h3>
              <p className="text-sm" style={{ color: "hsl(220,10%,60%)" }}>
                Sign a message with your wallet to load your credit identity from the database.
              </p>
              <button
                onClick={login}
                disabled={isLoading}
                className="btn-primary py-3 px-8 disabled:opacity-50"
              >
                {isLoading ? "Signing…" : "Sign In With Wallet →"}
              </button>
            </motion.div>
          )}

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* CreditSoul Identity */}
            <motion.div
              initial={{ opacity: 0, y: 15 }}
              animate={{ opacity: 1, y: 0 }}
              className="glass-card p-6 space-y-6"
            >
              <h3 className="text-lg font-bold text-white">CreditSoul Identity</h3>

              <div className="space-y-4">
                {[
                  {
                    label: "WALLET ADDRESS",
                    value: user?.wallet_address
                      ? `${user.wallet_address.slice(0, 10)}...${user.wallet_address.slice(-6)}`
                      : displayAddress,
                  },
                  {
                    label: "ENS NAME",
                    value: user?.ens_name || "Not set",
                  },
                  {
                    label: "DECENTRALIZED ID (DID)",
                    value: user?.did || "Not minted",
                  },
                  {
                    label: "SOULBOUND NFT",
                    value: user?.soul_token_id
                      ? `Minted (Token #${user.soul_token_id})`
                      : "Not minted",
                    badge: user?.soul_token_id ? "badge-success" : undefined,
                  },
                  {
                    label: "KYC STATUS",
                    value: user?.kyc_verified ? "Verified" : "Unverified",
                    badge: user?.kyc_verified ? "badge-success" : "badge-danger",
                  },
                  {
                    label: "MEMBER SINCE",
                    value: createdDate,
                  },
                ].map((row, i) => (
                  <div key={row.label} className="flex justify-between items-center pb-4"
                    style={{ borderBottom: i < 5 ? "1px solid rgba(255,255,255,0.05)" : "none" }}>
                    <span className="text-xs font-semibold" style={{ color: "hsl(220,10%,50%)" }}>{row.label}</span>
                    {row.badge ? (
                      <span className={`badge ${row.badge}`}>{row.value}</span>
                    ) : (
                      <span className="text-white text-sm font-mono-data">{row.value}</span>
                    )}
                  </div>
                ))}
              </div>
            </motion.div>

            {/* Reputation Statistics */}
            <motion.div
              initial={{ opacity: 0, y: 15 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 }}
              className="glass-card p-6 space-y-6"
            >
              <h3 className="text-lg font-bold text-white">Credit Profile</h3>

              {scoreLoading ? (
                <div className="space-y-3 animate-pulse">
                  {[1,2,3,4].map(i => <div key={i} className="h-12 rounded-xl bg-white/5" />)}
                </div>
              ) : (
                <div className="grid grid-cols-2 gap-4">
                  {[
                    { label: "CREDIT SCORE",       value: user?.current_score?.toString() ?? "500",  color: "#a78bfa" },
                    { label: "SCORE TIER",          value: user?.score_tier ?? "Fair",                color: "#60a5fa" },
                    { label: "RISK BAND",           value: user?.risk_band ?? "C",                    color: "#fbbf24" },
                    { label: "TRUST SCORE",         value: user?.trust_score ? `${Math.round(user.trust_score * 100)}%` : "50%", color: "#34d399" },
                    { label: "FRAUD PROBABILITY",  value: creditData ? `${(creditData.fraud_probability * 100).toFixed(1)}%` : "—", color: "#f472b6" },
                    { label: "ATTESTATIONS",        value: creditData ? String(creditData.explanations.length) : "—", color: "#fb923c" },
                  ].map(s => (
                    <div key={s.label} className="p-4 rounded-xl bg-white/5 border border-white/5">
                      <div className="text-xs" style={{ color: "hsl(220,10%,50%)" }}>{s.label}</div>
                      <div className="text-lg font-bold font-mono-data mt-1" style={{ color: s.color }}>{s.value}</div>
                    </div>
                  ))}
                </div>
              )}

              {/* Score components */}
              {creditData && (
                <div className="space-y-3 pt-4" style={{ borderTop: "1px solid rgba(255,255,255,0.05)" }}>
                  <h4 className="text-sm font-semibold text-white">Score Components</h4>
                  {Object.entries({
                    "Wallet Age":       creditData.components.wallet_age_score,
                    "Tx Frequency":     creditData.components.tx_frequency_score,
                    "Repayment":        creditData.components.repayment_score,
                    "DeFi Activity":    creditData.components.defi_score,
                    "Attestations":     creditData.components.attestation_score,
                    "AI Oracle":        creditData.components.ai_oracle_score,
                    "Governance":       creditData.components.governance_score,
                  }).map(([key, val]) => (
                    <div key={key}>
                      <div className="flex justify-between text-xs mb-1">
                        <span style={{ color: "hsl(220,10%,55%)" }}>{key}</span>
                        <span className="text-white font-mono-data">{val}/100</span>
                      </div>
                      <div className="h-1.5 rounded-full overflow-hidden" style={{ background: "rgba(255,255,255,0.07)" }}>
                        <div
                          className="h-full rounded-full transition-all duration-700"
                          style={{
                            width: `${val}%`,
                            background: val >= 70 ? "#34d399" : val >= 50 ? "#60a5fa" : "#f59e0b",
                          }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </motion.div>
          </div>
        </main>
      </div>
    </div>
  );
}
