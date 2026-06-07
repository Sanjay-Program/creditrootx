"use client";

import { motion } from "framer-motion";
import Link from "next/link";

export function HeroSection() {
  return (
    <section className="relative min-h-screen flex items-center justify-center overflow-hidden pt-20">

      {/* Ambient background glow */}
      <div className="absolute inset-0 pointer-events-none">
        <div
          className="absolute top-1/4 left-1/2 -translate-x-1/2 w-[900px] h-[600px] rounded-full opacity-20"
          style={{ background: "radial-gradient(ellipse, rgba(139,92,246,0.4) 0%, transparent 70%)" }}
        />
        <div
          className="absolute top-1/3 right-10 w-[400px] h-[400px] rounded-full opacity-10"
          style={{ background: "radial-gradient(ellipse, rgba(59,130,246,0.5) 0%, transparent 70%)" }}
        />
        <div
          className="absolute bottom-1/4 left-10 w-[300px] h-[300px] rounded-full opacity-10"
          style={{ background: "radial-gradient(ellipse, rgba(16,185,129,0.4) 0%, transparent 70%)" }}
        />
        {/* Grid lines */}
        <div
          className="absolute inset-0 opacity-[0.03]"
          style={{
            backgroundImage: `
              linear-gradient(rgba(139,92,246,1) 1px, transparent 1px),
              linear-gradient(90deg, rgba(139,92,246,1) 1px, transparent 1px)
            `,
            backgroundSize: "80px 80px",
          }}
        />
      </div>

      <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center">

        {/* Badge */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-full mb-8 text-sm font-medium"
          style={{
            background: "rgba(139,92,246,0.1)",
            border: "1px solid rgba(139,92,246,0.3)",
            color: "#a78bfa",
          }}
        >
          <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
          Live on Sepolia · Polygon Amoy · Base
        </motion.div>

        {/* Headline */}
        <motion.h1
          initial={{ opacity: 0, y: 30 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.7, delay: 0.1 }}
          className="text-5xl sm:text-6xl lg:text-8xl font-bold tracking-tight mb-6"
        >
          <span className="block text-white">Financial Identity</span>
          <span className="block gradient-text">For Everyone.</span>
        </motion.h1>

        {/* Subtitle */}
        <motion.p
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.2 }}
          className="text-xl sm:text-2xl max-w-3xl mx-auto mb-4 leading-relaxed"
          style={{ color: "hsl(220, 10%, 65%)" }}
        >
          AI-powered decentralized credit scoring, soulbound identity, and
          undercollateralized lending for the 1.4B globally unbanked.
        </motion.p>

        <motion.p
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 0.6, delay: 0.3 }}
          className="text-base mb-12"
          style={{ color: "hsl(220, 10%, 45%)" }}
        >
          Stripe + Plaid + Aave + Credit Bureau — reimagined for Web3.
        </motion.p>

        {/* CTA Buttons */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.4 }}
          className="flex flex-col sm:flex-row gap-4 justify-center items-center mb-16"
        >
          <Link href="/dashboard" className="btn-primary text-lg px-8 py-4 rounded-2xl">
            Launch App →
          </Link>
          <Link
            href="/score"
            className="btn-secondary text-lg px-8 py-4 rounded-2xl"
          >
            Check Credit Score
          </Link>
          <a
            href="#how-it-works"
            className="text-base font-medium transition-colors"
            style={{ color: "hsl(220, 10%, 55%)" }}
          >
            Learn more ↓
          </a>
        </motion.div>

        {/* Score Preview Card */}
        <motion.div
          initial={{ opacity: 0, y: 40, scale: 0.95 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          transition={{ duration: 0.8, delay: 0.5, ease: "easeOut" }}
          className="max-w-4xl mx-auto glass-card p-8 animate-pulse-glow"
        >
          <div className="grid grid-cols-3 sm:grid-cols-5 gap-6 items-center">

            {/* Score Meter */}
            <div className="col-span-3 sm:col-span-2 flex flex-col items-center gap-2">
              <MiniScoreMeter score={742} />
              <p className="text-sm" style={{ color: "hsl(220,10%,55%)" }}>Your Credit Score</p>
            </div>

            {/* Divider */}
            <div className="hidden sm:block w-px h-24 mx-auto" style={{ background: "rgba(255,255,255,0.07)" }} />

            {/* Stats */}
            <div className="col-span-3 sm:col-span-2 grid grid-cols-2 gap-4">
              {[
                { label: "Loan Capacity", value: "$12,500", color: "#a78bfa" },
                { label: "APY Rate",      value: "8.4%",    color: "#60a5fa" },
                { label: "Trust Score",   value: "87%",     color: "#34d399" },
                { label: "Attestations",  value: "12",      color: "#fbbf24" },
              ].map((stat) => (
                <div key={stat.label} className="text-center">
                  <div className="text-xl font-bold font-mono-data" style={{ color: stat.color }}>
                    {stat.value}
                  </div>
                  <div className="text-xs mt-0.5" style={{ color: "hsl(220,10%,50%)" }}>
                    {stat.label}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* AI Explanation strip */}
          <div
            className="mt-6 pt-6 flex gap-3 overflow-x-auto pb-1"
            style={{ borderTop: "1px solid rgba(255,255,255,0.05)" }}
          >
            {[
              { label: "+35 Repayment Consistency", color: "#34d399" },
              { label: "+20 Wallet Age",             color: "#34d399" },
              { label: "+15 DeFi Diversity",         color: "#60a5fa" },
              { label: "-8 Tx Burst Pattern",        color: "#f87171" },
            ].map((item) => (
              <span
                key={item.label}
                className="badge whitespace-nowrap"
                style={{ background: `${item.color}18`, color: item.color, border: `1px solid ${item.color}30` }}
              >
                {item.label}
              </span>
            ))}
          </div>
        </motion.div>
      </div>
    </section>
  );
}

// =========================================================
// MINI SCORE METER (SVG)
// =========================================================
function MiniScoreMeter({ score }: { score: number }) {
  const radius = 70;
  const circ   = 2 * Math.PI * radius;
  const arc    = circ * 0.75; // 270° arc
  const pct    = (score - 300) / 600;
  const offset = arc - pct * arc;

  const color =
    score >= 800 ? "#10b981" :
    score >= 650 ? "#8b5cf6" :
    score >= 500 ? "#3b82f6" :
    score >= 400 ? "#f59e0b" : "#ef4444";

  return (
    <svg width="160" height="160" viewBox="0 0 160 160">
      {/* Background ring */}
      <circle
        cx="80" cy="80" r={radius}
        fill="none"
        stroke="rgba(255,255,255,0.05)"
        strokeWidth="12"
        strokeLinecap="round"
        strokeDasharray={`${arc} ${circ}`}
        style={{ transform: "rotate(135deg)", transformOrigin: "80px 80px" }}
      />
      {/* Score ring */}
      <circle
        cx="80" cy="80" r={radius}
        fill="none"
        stroke={color}
        strokeWidth="12"
        strokeLinecap="round"
        strokeDasharray={`${arc - offset} ${circ}`}
        style={{
          transform: "rotate(135deg)",
          transformOrigin: "80px 80px",
          filter: `drop-shadow(0 0 8px ${color}80)`,
          transition: "stroke-dasharray 1.5s ease-out",
        }}
      />
      {/* Score text */}
      <text x="80" y="75" textAnchor="middle" fill="white" fontSize="28" fontWeight="700" fontFamily="var(--font-inter)">
        {score}
      </text>
      <text x="80" y="95" textAnchor="middle" fill={color} fontSize="11" fontWeight="600" fontFamily="var(--font-inter)">
        VERY GOOD
      </text>
    </svg>
  );
}
