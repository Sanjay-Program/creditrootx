"use client";

import { useState, useEffect } from "react";
import { motion } from "framer-motion";
import { useAccount } from "wagmi";
import { Sidebar } from "@/components/dashboard/DashboardPage";
import { api, GovernanceProposal } from "@/lib/api";

export default function GovernancePage() {
  const { address, isConnected } = useAccount();
  const [mounted,    setMounted]    = useState(false);
  const [proposals,  setProposals]  = useState<GovernanceProposal[]>([]);
  const [treasury,   setTreasury]   = useState<{ usdc_balance: number; cxg_staked: number } | null>(null);
  const [loading,    setLoading]    = useState(true);

  useEffect(() => { setMounted(true); }, []);

  useEffect(() => {
    setLoading(true);
    Promise.all([
      api.getGovernanceProposals().then(setProposals),
      api.getTreasury().then(setTreasury),
    ])
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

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
              <h1 className="text-2xl font-bold text-white">DAO Governance Portal</h1>
              <p className="text-sm mt-1 font-mono-data" style={{ color: "hsl(220,10%,50%)" }}>
                {displayAddress}
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Proposals */}
            <div className="lg:col-span-2 space-y-5">
              {loading ? (
                Array.from({ length: 2 }).map((_, i) => (
                  <div key={i} className="glass-card p-6 animate-pulse h-36" />
                ))
              ) : proposals.length === 0 ? (
                <div className="glass-card p-8 text-center" style={{ color: "hsl(220,10%,50%)" }}>
                  No active proposals found.
                </div>
              ) : (
                proposals.map((p, idx) => {
                  const total = p.votes_for + p.votes_against + p.votes_abstain;
                  const forPct = total > 0 ? Math.round((p.votes_for / total) * 100) : 0;
                  return (
                    <motion.div
                      key={p.id}
                      initial={{ opacity: 0, x: -15 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: idx * 0.08 }}
                      className="glass-card p-6 space-y-4"
                    >
                      <div className="flex justify-between items-center">
                        <span className="font-mono-data text-violet-400 font-bold text-sm">
                          {p.on_chain_id ? `CRP-${String(parseInt(p.on_chain_id) + 11).padStart(3,"0")}` : p.id.slice(0,8)}
                        </span>
                        <span className={`badge ${p.status === "active" ? "badge-info animate-pulse" : p.status === "passed" ? "badge-success" : "badge-danger"}`}>
                          {p.status.charAt(0).toUpperCase() + p.status.slice(1)}
                        </span>
                      </div>
                      <h3 className="text-base font-bold text-white">{p.title}</h3>
                      {p.description && (
                        <p className="text-xs leading-relaxed" style={{ color: "hsl(220,10%,55%)" }}>
                          {p.description}
                        </p>
                      )}

                      {/* Vote progress bar */}
                      <div className="space-y-2">
                        <div className="flex justify-between text-xs" style={{ color: "hsl(220,10%,50%)" }}>
                          <span>For {forPct}%</span>
                          <span>Against {100 - forPct}%</span>
                        </div>
                        <div className="h-1.5 rounded-full overflow-hidden" style={{ background: "rgba(255,255,255,0.07)" }}>
                          <div
                            className="h-full rounded-full transition-all duration-700"
                            style={{ width: `${forPct}%`, background: "linear-gradient(90deg,#34d399,#10b981)" }}
                          />
                        </div>
                      </div>

                      <div className="grid grid-cols-3 gap-4 text-xs pt-3" style={{ borderTop: "1px solid rgba(255,255,255,0.05)" }}>
                        <div>
                          <div style={{ color: "hsl(220,10%,50%)" }}>VOTES FOR</div>
                          <div className="font-mono-data text-emerald-400 font-bold text-sm mt-0.5">
                            {(p.votes_for / 1e6).toFixed(1)}M CXG
                          </div>
                        </div>
                        <div>
                          <div style={{ color: "hsl(220,10%,50%)" }}>AGAINST</div>
                          <div className="font-mono-data text-rose-400 font-bold text-sm mt-0.5">
                            {(p.votes_against / 1000).toFixed(0)}k CXG
                          </div>
                        </div>
                        <div>
                          <div style={{ color: "hsl(220,10%,50%)" }}>ABSTAIN</div>
                          <div className="font-mono-data text-yellow-400 font-bold text-sm mt-0.5">
                            {(p.votes_abstain / 1000).toFixed(0)}k CXG
                          </div>
                        </div>
                      </div>

                      {p.status === "active" && (
                        <div className="flex gap-3 pt-2">
                          <button className="flex-1 py-2 text-sm font-bold rounded-xl text-emerald-400 border border-emerald-400/30 hover:bg-emerald-400/10 transition-colors">
                            Vote For
                          </button>
                          <button className="flex-1 py-2 text-sm font-bold rounded-xl text-rose-400 border border-rose-400/30 hover:bg-rose-400/10 transition-colors">
                            Vote Against
                          </button>
                        </div>
                      )}
                    </motion.div>
                  );
                })
              )}
            </div>

            {/* Staking sidebar */}
            <motion.div
              initial={{ opacity: 0, y: 15 }}
              animate={{ opacity: 1, y: 0 }}
              className="glass-card p-6 h-fit space-y-6"
            >
              <h3 className="text-lg font-bold text-white">Staking & Voting Weight</h3>
              <p className="text-sm" style={{ color: "hsl(220,10%,60%)" }}>
                Stake CXG governance tokens to receive voting power in CreditRoot X proposals.
              </p>

              {treasury && (
                <div className="space-y-3">
                  <div className="flex justify-between text-xs py-2" style={{ borderBottom: "1px solid rgba(255,255,255,0.05)", color: "hsl(220,10%,50%)" }}>
                    <span>Treasury Balance</span>
                    <span className="text-white font-bold font-mono-data">
                      ${(treasury.usdc_balance / 1000).toFixed(0)}k USDC
                    </span>
                  </div>
                  <div className="flex justify-between text-xs py-2" style={{ color: "hsl(220,10%,50%)" }}>
                    <span>Total CXG Staked</span>
                    <span className="text-white font-bold font-mono-data">
                      {(treasury.cxg_staked / 1e6).toFixed(1)}M CXG
                    </span>
                  </div>
                </div>
              )}

              <div className="space-y-4">
                <div>
                  <div className="flex justify-between text-xs" style={{ color: "hsl(220,10%,50%)" }}>
                    <span>Your Voting Power</span>
                    <span className="text-white font-bold font-mono-data">
                      {isConnected ? "25,000 CXG" : "—"}
                    </span>
                  </div>
                </div>
                <button className="btn-primary w-full py-3 text-sm font-bold">
                  Stake CXG Tokens
                </button>
              </div>
            </motion.div>
          </div>
        </main>
      </div>
    </div>
  );
}
