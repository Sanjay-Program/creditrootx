"use client";

import { useState, useEffect } from "react";
import { motion } from "framer-motion";
import { useAccount } from "wagmi";
import { Sidebar } from "@/components/dashboard/DashboardPage";
import { api, LoanEligibility, LoanSimulation } from "@/lib/api";

const DURATIONS = [30, 90, 180];

export default function BorrowPage() {
  const { address, isConnected }              = useAccount();
  const [mounted,     setMounted]             = useState(false);
  const [eligibility, setEligibility]         = useState<LoanEligibility | null>(null);
  const [simulation,  setSimulation]          = useState<LoanSimulation | null>(null);
  const [loanAmount,  setLoanAmount]          = useState(5000);
  const [duration,    setDuration]            = useState(90);
  const [loading,     setLoading]             = useState(false);
  const [simLoading,  setSimLoading]          = useState(false);

  useEffect(() => { setMounted(true); }, []);

  useEffect(() => {
    if (!address) return;
    setLoading(true);
    api.getLoanEligibility(address, loanAmount)
      .then(setEligibility)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [address]);

  // Re-run simulation when inputs change
  useEffect(() => {
    if (!address || !eligibility?.eligible) return;
    setSimLoading(true);
    api.simulateLoan(address, loanAmount, duration)
      .then(setSimulation)
      .catch(() => {})
      .finally(() => setSimLoading(false));
  }, [address, loanAmount, duration, eligibility]);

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
              <h1 className="text-2xl font-bold text-white">Undercollateralized Borrowing</h1>
              <p className="text-sm mt-1 font-mono-data" style={{ color: "hsl(220,10%,50%)" }}>
                {displayAddress}
              </p>
            </div>
          </div>

          {/* Eligibility banner */}
          {eligibility && (
            <motion.div
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              className={`glass-card p-4 flex items-center gap-4 ${!eligibility.eligible ? "border-red-500/30" : ""}`}
              style={eligibility.eligible ? {} : { borderColor: "rgba(239,68,68,0.3)" }}
            >
              <div className="w-10 h-10 rounded-xl flex items-center justify-center text-lg"
                style={{ background: eligibility.eligible ? "rgba(52,211,153,0.1)" : "rgba(239,68,68,0.1)" }}>
                {eligibility.eligible ? "✅" : "❌"}
              </div>
              <div className="flex-1">
                <div className="text-sm font-bold text-white">
                  {eligibility.eligible
                    ? `You qualify for up to $${eligibility.max_loan_usdc.toLocaleString()} USDC`
                    : "Credit score too low for borrowing (minimum 400)"}
                </div>
                <div className="text-xs mt-0.5" style={{ color: "hsl(220,10%,55%)" }}>
                  Credit Score: <strong className="text-violet-400">{eligibility.credit_score}</strong>
                  {" · "}{eligibility.score_tier}
                  {" · "}APY from <strong className="text-emerald-400">{eligibility.estimated_apy}%</strong>
                </div>
              </div>
            </motion.div>
          )}

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Loan Configurator */}
            <motion.div
              initial={{ opacity: 0, y: 15 }}
              animate={{ opacity: 1, y: 0 }}
              className="glass-card p-6 col-span-2 space-y-6"
            >
              <h3 className="text-lg font-bold text-white">Configure Loan</h3>
              <p className="text-sm" style={{ color: "hsl(220,10%,60%)" }}>
                Based on your{" "}
                <strong style={{ color: "#a78bfa" }}>{eligibility?.credit_score ?? "—"} Credit Score</strong>,
                you qualify for up to{" "}
                <strong style={{ color: "#34d399" }}>${eligibility?.max_loan_usdc?.toLocaleString() ?? "—"}</strong>.
              </p>

              <div className="space-y-5">
                <div>
                  <label className="text-xs font-semibold block mb-2" style={{ color: "hsl(220,10%,50%)" }}>
                    BORROW AMOUNT (USDC)
                  </label>
                  <div className="relative">
                    <input
                      type="number"
                      value={loanAmount}
                      onChange={(e) => setLoanAmount(Math.max(100, Math.min(50000, Number(e.target.value))))}
                      className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white font-mono-data focus:outline-none focus:border-violet-500"
                    />
                    <span className="absolute right-4 top-3.5 text-sm font-semibold" style={{ color: "rgba(255,255,255,0.4)" }}>USDC</span>
                  </div>
                  {eligibility && loanAmount > eligibility.max_loan_usdc && (
                    <p className="text-xs mt-1 text-red-400">Exceeds your max limit of ${eligibility.max_loan_usdc.toLocaleString()}</p>
                  )}
                </div>

                <div>
                  <label className="text-xs font-semibold block mb-2" style={{ color: "hsl(220,10%,50%)" }}>LOAN DURATION</label>
                  <div className="grid grid-cols-3 gap-3">
                    {DURATIONS.map((d) => (
                      <button
                        key={d}
                        onClick={() => setDuration(d)}
                        className={`py-3 rounded-xl text-sm font-semibold border transition-colors ${
                          duration === d
                            ? "border-violet-500 bg-violet-500/10 text-white"
                            : "border-white/10 text-white/60 hover:border-white/20"
                        }`}
                      >
                        {d} Days
                      </button>
                    ))}
                  </div>
                </div>
              </div>

              <div className="pt-6" style={{ borderTop: "1px solid rgba(255,255,255,0.05)" }}>
                <button
                  disabled={!eligibility?.eligible || loading}
                  className="btn-primary w-full py-4 text-sm font-bold disabled:opacity-40 disabled:cursor-not-allowed"
                >
                  {!isConnected ? "Connect Wallet to Borrow"
                   : !eligibility ? "Checking Eligibility…"
                   : !eligibility.eligible ? "Ineligible — Improve Your Score"
                   : "Request Instant Loan Payout →"}
                </button>
              </div>
            </motion.div>

            {/* Loan Breakdown */}
            <motion.div
              initial={{ opacity: 0, y: 15 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 }}
              className="glass-card p-6 space-y-6"
            >
              <h3 className="text-lg font-bold text-white">Loan Breakdown</h3>

              {simLoading ? (
                <div className="space-y-3 animate-pulse">
                  {[1,2,3,4].map(i => (
                    <div key={i} className="h-6 rounded bg-white/5" />
                  ))}
                </div>
              ) : simulation ? (
                <div className="space-y-4 text-sm">
                  {[
                    { label: "Borrow Rate (APY)",   value: `${simulation.apy_percent}%`,                     color: "#a78bfa" },
                    { label: "Origination Fee",      value: "0.5%",                                           color: "white"   },
                    { label: "Total Interest",        value: `$${simulation.total_interest_usdc.toFixed(2)}`, color: "#60a5fa" },
                    { label: "Total Repayable",       value: `$${simulation.total_repayable.toFixed(2)}`,     color: "white"   },
                    { label: "Weekly Repayment",      value: `$${simulation.weekly_payment_usdc.toFixed(2)}`, color: "#34d399" },
                    { label: "Collateral Required",   value: simulation.collateral_required > 0 ? `${simulation.collateral_required} ETH` : "None (SoulBound NFT)", color: "#34d399" },
                  ].map(row => (
                    <div key={row.label} className="flex justify-between" style={{ borderBottom: "1px solid rgba(255,255,255,0.04)", paddingBottom: 8 }}>
                      <span style={{ color: "hsl(220,10%,55%)" }}>{row.label}</span>
                      <span className="font-mono-data font-bold" style={{ color: row.color }}>{row.value}</span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm" style={{ color: "hsl(220,10%,55%)" }}>
                  Connect your wallet to see your personalised loan terms.
                </p>
              )}

              <div className="p-4 rounded-xl text-xs leading-relaxed" style={{ background: "rgba(139,92,246,0.05)", border: "1px solid rgba(139,92,246,0.1)", color: "hsl(220,10%,60%)" }}>
                🔒 Repaying on time will boost your CreditScore by an estimated <strong style={{ color: "#a78bfa" }}>+45 points</strong>.
              </div>
            </motion.div>
          </div>
        </main>
      </div>
    </div>
  );
}
