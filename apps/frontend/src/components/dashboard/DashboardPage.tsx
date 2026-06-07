"use client";

import { useState, useEffect } from "react";
import { motion } from "framer-motion";
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  BarChart, Bar, PieChart, Pie, Cell,
} from "recharts";
import { useAccount } from "wagmi";
import { ConnectButton } from "@rainbow-me/rainbowkit";
import { usePathname } from "next/navigation";
import { useAuth } from "@/contexts/AuthContext";
import { api, CreditScore, ScoreHistoryEntry } from "@/lib/api";

// =========================================================
// MOCK DATA
// =========================================================
const scoreHistory = [
  { month: "Nov", score: 500 },
  { month: "Dec", score: 545 },
  { month: "Jan", score: 580 },
  { month: "Feb", score: 610 },
  { month: "Mar", score: 660 },
  { month: "Apr", score: 695 },
  { month: "May", score: 720 },
];

const loanActivity = [
  { month: "Jan", borrowed: 2000, repaid: 0 },
  { month: "Feb", borrowed: 0,    repaid: 500 },
  { month: "Mar", borrowed: 3500, repaid: 0 },
  { month: "Apr", borrowed: 0,    repaid: 1200 },
  { month: "May", borrowed: 5000, repaid: 2300 },
];

const riskBreakdown = [
  { name: "Repayment",    value: 35, color: "#34d399" },
  { name: "Wallet Age",   value: 20, color: "#a78bfa" },
  { name: "DeFi Score",   value: 18, color: "#60a5fa" },
  { name: "Attestations", value: 15, color: "#fbbf24" },
  { name: "AI Oracle",    value: 12, color: "#f472b6" },
];


// =========================================================
// MAIN DASHBOARD
// =========================================================
export function DashboardPage() {
  const { address, isConnected }           = useAccount();
  const { isAuthenticated, user, login }   = useAuth();
  const [mounted,      setMounted]         = useState(false);
  const [creditData,   setCreditData]      = useState<CreditScore | null>(null);
  const [history,      setHistory]         = useState<ScoreHistoryEntry[]>([]);
  const [dataLoading,  setDataLoading]     = useState(false);

  useEffect(() => { setMounted(true); }, []);

  // Load real credit score when wallet is connected
  useEffect(() => {
    if (!address) return;
    setDataLoading(true);
    api.getCreditScore(address)
      .then(setCreditData)
      .catch(() => {})
      .finally(() => setDataLoading(false));
    api.getScoreHistory(address, 7)
      .then(setHistory)
      .catch(() => {});
  }, [address]);

  const score = creditData?.score ?? 500;
  const tier  = creditData?.tier  ?? "Fair";

  const displayAddress = isConnected && address
    ? `${address.slice(0, 6)}...${address.slice(-4)}`
    : "Wallet Not Connected";

  if (!mounted) {
    return (
      <div className="min-h-screen flex items-center justify-center" style={{ background: "#0a0a0f" }}>
        <div className="w-8 h-8 rounded-full border-2 border-violet-500 border-t-transparent animate-spin" />
      </div>
    );
  }

  return (

    <div
      className="min-h-screen"
      style={{
        background: "linear-gradient(135deg, #0a0a0f 0%, #0d0d18 100%)",
      }}
    >
      {/* Sidebar + Main layout */}
      <div className="flex">
        <Sidebar />

        <main className="flex-1 ml-64 p-8 space-y-8">
          {/* Header */}
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-bold text-white">Dashboard</h1>
              <p className="text-sm mt-1 font-mono-data" style={{ color: "hsl(220,10%,50%)" }}>
                {displayAddress}
              </p>
            </div>
            <div className="flex items-center gap-3">
              <ConnectButton />
              <button className="btn-secondary py-2 px-4 text-sm">Refresh Score</button>
            </div>
          </div>


          {/* Top Stats Row */}
          <div className="grid grid-cols-4 gap-5">
            <StatCard
              label="Credit Score" icon="📊" color="#a78bfa" delta="+25"
              value={dataLoading ? "…" : score.toString()}
              sub={dataLoading ? "Loading…" : tier}
            />
            <StatCard
              label="Loan Capacity" icon="💰" color="#34d399" delta="+$2k"
              value={creditData ? `$${Math.round(creditData.trust_score * 25000).toLocaleString()}` : "$0"}
              sub="Available"
            />
            <StatCard
              label="Trust Score" icon="🤝" color="#60a5fa" delta="+3%"
              value={creditData ? `${Math.round(creditData.trust_score * 100)}%` : "—"}
              sub="Community"
            />
            <StatCard
              label="Current APY" icon="📈" color="#fbbf24"
              value={creditData ? `${((900 - score) * 0.06 + 5).toFixed(1)}%` : "—"}
              sub="Your Rate"
            />
          </div>

          {/* Score + Explanation row */}
          <div className="grid grid-cols-3 gap-5">
            {/* Score Meter */}
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              className="glass-card p-6 col-span-1 flex flex-col items-center gap-4"
            >
              <h2 className="text-sm font-semibold uppercase tracking-widest self-start"
                style={{ color: "hsl(220,10%,50%)" }}>
                Credit Score
              </h2>
              <ScoreMeter score={score} />
              <div className="w-full grid grid-cols-3 gap-2 text-center text-xs mt-2">
                <div>
                  <div className="font-bold text-white">3</div>
                  <div style={{ color: "hsl(220,10%,50%)" }}>Loans</div>
                </div>
                <div>
                  <div className="font-bold text-white">100%</div>
                  <div style={{ color: "hsl(220,10%,50%)" }}>On-Time</div>
                </div>
                <div>
                  <div className="font-bold text-white">12</div>
                  <div style={{ color: "hsl(220,10%,50%)" }}>Vouches</div>
                </div>
              </div>
            </motion.div>

            {/* Score History Chart */}
            <motion.div
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: 0.1 }}
              className="glass-card p-6 col-span-2"
            >
              <h2 className="text-sm font-semibold uppercase tracking-widest mb-4"
                style={{ color: "hsl(220,10%,50%)" }}>
                Score History
              </h2>
              <ResponsiveContainer width="100%" height={180}>
                <AreaChart data={scoreHistory}>
                  <defs>
                    <linearGradient id="scoreGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%"  stopColor="#8b5cf6" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="#8b5cf6" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" />
                  <XAxis dataKey="month" tick={{ fill: "rgba(255,255,255,0.4)", fontSize: 11 }} axisLine={false} tickLine={false} />
                  <YAxis domain={[450, 800]} tick={{ fill: "rgba(255,255,255,0.4)", fontSize: 11 }} axisLine={false} tickLine={false} />
                  <Tooltip
                    contentStyle={{ background: "rgba(15,15,25,0.95)", border: "1px solid rgba(139,92,246,0.3)", borderRadius: 8, fontSize: 12 }}
                    labelStyle={{ color: "rgba(255,255,255,0.8)" }}
                    itemStyle={{ color: "#a78bfa" }}
                  />
                  <Area type="monotone" dataKey="score" stroke="#8b5cf6" strokeWidth={2} fill="url(#scoreGrad)" dot={{ fill: "#8b5cf6", r: 4 }} />
                </AreaChart>
              </ResponsiveContainer>
            </motion.div>
          </div>

          {/* AI Explainability Panel */}
          <ExplainabilityPanel />

          {/* Loan Activity + Risk Breakdown */}
          <div className="grid grid-cols-2 gap-5">
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2 }}
              className="glass-card p-6"
            >
              <h2 className="text-sm font-semibold uppercase tracking-widest mb-4"
                style={{ color: "hsl(220,10%,50%)" }}>
                Loan Activity
              </h2>
              <ResponsiveContainer width="100%" height={160}>
                <BarChart data={loanActivity}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" />
                  <XAxis dataKey="month" tick={{ fill: "rgba(255,255,255,0.4)", fontSize: 11 }} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fill: "rgba(255,255,255,0.4)", fontSize: 11 }} axisLine={false} tickLine={false} />
                  <Tooltip contentStyle={{ background: "rgba(15,15,25,0.95)", border: "1px solid rgba(139,92,246,0.3)", borderRadius: 8, fontSize: 12 }} />
                  <Bar dataKey="borrowed" name="Borrowed" fill="#8b5cf6" radius={[4,4,0,0]} />
                  <Bar dataKey="repaid"   name="Repaid"   fill="#10b981" radius={[4,4,0,0]} />
                </BarChart>
              </ResponsiveContainer>
            </motion.div>

            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.25 }}
              className="glass-card p-6 flex flex-col gap-4"
            >
              <h2 className="text-sm font-semibold uppercase tracking-widest"
                style={{ color: "hsl(220,10%,50%)" }}>
                Score Composition
              </h2>
              <div className="flex items-center gap-6">
                <PieChart width={100} height={100}>
                  <Pie data={riskBreakdown} cx={50} cy={50} innerRadius={28} outerRadius={46} dataKey="value" strokeWidth={0}>
                    {riskBreakdown.map((entry) => (
                      <Cell key={entry.name} fill={entry.color} />
                    ))}
                  </Pie>
                </PieChart>
                <div className="flex-1 space-y-2">
                  {riskBreakdown.map((item) => (
                    <div key={item.name} className="flex items-center justify-between text-xs">
                      <div className="flex items-center gap-2">
                        <span className="w-2 h-2 rounded-full flex-shrink-0" style={{ background: item.color }} />
                        <span style={{ color: "hsl(220,10%,65%)" }}>{item.name}</span>
                      </div>
                      <span className="font-semibold font-mono-data" style={{ color: item.color }}>
                        {item.value}%
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </motion.div>
          </div>

          {/* Recent Loans Table */}
          <RecentLoans />
        </main>
      </div>
    </div>
  );
}

// =========================================================
// SUB-COMPONENTS
// =========================================================

function StatCard({
  label, value, sub, color, icon, delta,
}: {
  label: string; value: string; sub: string; color: string; icon: string; delta?: string;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="glass-card p-5 flex flex-col gap-3"
    >
      <div className="flex items-center justify-between">
        <span className="text-xl">{icon}</span>
        {delta && (
          <span className="text-xs font-medium px-2 py-0.5 rounded-full"
            style={{ background: "rgba(16,185,129,0.12)", color: "#34d399" }}>
            {delta}
          </span>
        )}
      </div>
      <div>
        <div className="text-2xl font-bold font-mono-data" style={{ color }}>{value}</div>
        <div className="text-xs mt-0.5" style={{ color: "hsl(220,10%,50%)" }}>{label}</div>
        <div className="text-xs mt-0.5 font-medium" style={{ color: "hsl(220,10%,40%)" }}>{sub}</div>
      </div>
    </motion.div>
  );
}

function ScoreMeter({ score }: { score: number }) {
  const radius = 80;
  const circ   = 2 * Math.PI * radius;
  const arc    = circ * 0.75;
  const pct    = (score - 300) / 600;
  const offset = arc - pct * arc;

  const color =
    score >= 800 ? "#10b981" :
    score >= 650 ? "#8b5cf6" :
    score >= 500 ? "#3b82f6" : "#f59e0b";

  return (
    <svg width="180" height="180" viewBox="0 0 180 180">
      <circle cx="90" cy="90" r={radius} fill="none"
        stroke="rgba(255,255,255,0.05)" strokeWidth="14" strokeLinecap="round"
        strokeDasharray={`${arc} ${circ}`}
        style={{ transform: "rotate(135deg)", transformOrigin: "90px 90px" }} />
      <circle cx="90" cy="90" r={radius} fill="none"
        stroke={color} strokeWidth="14" strokeLinecap="round"
        strokeDasharray={`${arc - offset} ${circ}`}
        style={{
          transform: "rotate(135deg)", transformOrigin: "90px 90px",
          filter: `drop-shadow(0 0 10px ${color}80)`,
          transition: "stroke-dasharray 1.8s cubic-bezier(.4,0,.2,1)",
        }} />
      <text x="90" y="85" textAnchor="middle" fill="white" fontSize="32" fontWeight="700">{score}</text>
      <text x="90" y="105" textAnchor="middle" fill={color} fontSize="12" fontWeight="600">VERY GOOD</text>
      <text x="90" y="122" textAnchor="middle" fill="rgba(255,255,255,0.3)" fontSize="10">300 — 900</text>
    </svg>
  );
}

function ExplainabilityPanel() {
  const factors = [
    { label: "Repayment Consistency",   value: "+35", color: "#34d399", bar: 85, desc: "100% on-time across 3 loans" },
    { label: "Wallet Age",              value: "+20", color: "#34d399", bar: 65, desc: "Wallet active 2.3 years" },
    { label: "DeFi Protocol Diversity", value: "+15", color: "#60a5fa", bar: 55, desc: "8 unique protocol interactions" },
    { label: "DAO Participation",       value: "+10", color: "#a78bfa", bar: 40, desc: "5 governance votes cast" },
    { label: "Tx Burst Pattern",        value: "-8",  color: "#f87171", bar: 30, desc: "Irregular activity clusters detected" },
  ];

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.15 }}
      className="glass-card p-6"
    >
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-sm font-semibold uppercase tracking-widest"
          style={{ color: "hsl(220,10%,50%)" }}>
          AI Explainability · Score Drivers
        </h2>
        <span className="badge badge-info text-xs">SHAP Analysis</span>
      </div>

      <div className="space-y-3">
        {factors.map((f) => (
          <div key={f.label} className="flex items-center gap-4">
            <span
              className="text-sm font-bold font-mono-data w-12 text-right flex-shrink-0"
              style={{ color: f.color }}
            >
              {f.value}
            </span>
            <div className="flex-1">
              <div className="flex justify-between text-xs mb-1">
                <span style={{ color: "hsl(220,10%,75%)" }}>{f.label}</span>
                <span style={{ color: "hsl(220,10%,50%)" }}>{f.desc}</span>
              </div>
              <div className="h-1.5 rounded-full" style={{ background: "rgba(255,255,255,0.05)" }}>
                <div
                  className="h-full rounded-full transition-all duration-1000"
                  style={{ width: `${f.bar}%`, background: f.color, boxShadow: `0 0 6px ${f.color}60` }}
                />
              </div>
            </div>
          </div>
        ))}
      </div>
    </motion.div>
  );
}

function RecentLoans() {
  const loans = [
    { id: "#001", amount: "$2,000", apy: "7.2%", status: "Repaid",  score: 680, due: "2026-03-15" },
    { id: "#002", amount: "$3,500", apy: "8.1%", status: "Active",  score: 710, due: "2026-07-01" },
    { id: "#003", amount: "$5,000", apy: "8.4%", status: "Active",  score: 720, due: "2026-08-30" },
  ];

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.3 }}
      className="glass-card overflow-hidden"
    >
      <div className="p-6 flex items-center justify-between">
        <h2 className="text-sm font-semibold uppercase tracking-widest"
          style={{ color: "hsl(220,10%,50%)" }}>
          Recent Loans
        </h2>
        <a href="/borrow" className="text-xs" style={{ color: "#a78bfa" }}>View all →</a>
      </div>
      <table className="w-full data-table">
        <thead>
          <tr>
            {["ID", "Amount", "APY", "Score at Issuance", "Due Date", "Status"].map((h) => (
              <th key={h} className="text-left">{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {loans.map((loan) => (
            <tr key={loan.id}>
              <td className="font-mono-data text-sm text-white">{loan.id}</td>
              <td className="font-semibold" style={{ color: "#34d399" }}>{loan.amount}</td>
              <td className="font-mono-data text-sm" style={{ color: "#fbbf24" }}>{loan.apy}</td>
              <td className="font-mono-data text-sm" style={{ color: "#a78bfa" }}>{loan.score}</td>
              <td className="text-sm" style={{ color: "hsl(220,10%,60%)" }}>{loan.due}</td>
              <td>
                <span className={`badge ${loan.status === "Repaid" ? "badge-success" : "badge-info"}`}>
                  {loan.status}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </motion.div>
  );
}

// =========================================================
// SIDEBAR
// =========================================================
export function Sidebar() {
  const pathname = usePathname();
  const links = [
    { href: "/dashboard",  icon: "📊", label: "Dashboard"   },
    { href: "/score",      icon: "🎯", label: "Score"       },
    { href: "/borrow",     icon: "💰", label: "Borrow"      },
    { href: "/lend",       icon: "📈", label: "Lend"        },
    { href: "/governance", icon: "🏛️", label: "Governance"   },
    { href: "/profile",    icon: "👤", label: "Profile"      },
    { href: "/admin",      icon: "⚙️", label: "Admin"        },
  ];

  return (
    <aside
      className="fixed left-0 top-0 h-full w-64 flex flex-col"
      style={{
        background: "rgba(10,10,15,0.95)",
        borderRight: "1px solid rgba(255,255,255,0.05)",
        backdropFilter: "blur(20px)",
      }}
    >
      {/* Logo */}
      <div className="p-6" style={{ borderBottom: "1px solid rgba(255,255,255,0.05)" }}>
        <a href="/" className="flex items-center gap-2">
          <div
            className="w-9 h-9 rounded-xl flex items-center justify-center text-sm font-bold text-white"
            style={{ background: "linear-gradient(135deg, #8b5cf6, #3b82f6)" }}
          >
            CX
          </div>
          <div>
            <div className="font-bold text-white text-sm">CREDITROOT X</div>
            <div className="text-xs" style={{ color: "hsl(220,10%,45%)" }}>v1.0 · Sepolia</div>
          </div>
        </a>
      </div>

      {/* Nav */}
      <nav className="flex-1 p-4 space-y-1">
        {links.map((link) => {
          const active = pathname === link.href;
          return (
            <a
              key={link.href}
              href={link.href}
              className={`flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-200 ${
                active
                  ? "text-white"
                  : ""
              }`}
              style={
                active
                  ? { background: "rgba(139,92,246,0.15)", color: "#c4b5fd", borderLeft: "3px solid #8b5cf6" }
                  : { color: "hsl(220,10%,55%)" }
              }
            >
              <span>{link.icon}</span>
              {link.label}
            </a>
          );
        })}
      </nav>


      {/* Bottom */}
      <div
        className="p-4"
        style={{ borderTop: "1px solid rgba(255,255,255,0.05)" }}
      >
        <div className="glass-card p-3">
          <div className="text-xs font-medium text-white mb-1">Fraud Risk</div>
          <div className="flex items-center gap-2">
            <div className="flex-1 h-1.5 rounded-full" style={{ background: "rgba(255,255,255,0.05)" }}>
              <div className="h-full rounded-full" style={{ width: "3%", background: "#34d399" }} />
            </div>
            <span className="text-xs font-mono-data" style={{ color: "#34d399" }}>3%</span>
          </div>
          <div className="text-xs mt-1" style={{ color: "hsl(220,10%,45%)" }}>Very Low Risk</div>
        </div>
      </div>
    </aside>
  );
}
