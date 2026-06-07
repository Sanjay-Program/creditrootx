"use client";

import { motion } from "framer-motion";
import Link from "next/link";
import { ConnectButton } from "@rainbow-me/rainbowkit";

export default function OnboardPage() {
  const steps = [
    { icon: "🔗", title: "Connect Your Wallet", desc: "Use MetaMask, WalletConnect, or any EVM-compatible wallet to get started." },
    { icon: "✍️", title: "Sign With Ethereum", desc: "Sign a one-time message to verify ownership. No gas fees, no transactions." },
    { icon: "📊", title: "Get Your Credit Score", desc: "Our AI engine analyses your on-chain history and produces your CreditSoul score instantly." },
    { icon: "💸", title: "Access Undercollateralized Loans", desc: "Borrow USDC based on your reputation — no overcollateralization required." },
  ];

  return (
    <div className="min-h-screen flex flex-col items-center justify-center px-4"
      style={{ background: "linear-gradient(135deg, #0a0a0f 0%, #0d0d18 100%)" }}>
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="max-w-xl w-full space-y-10 text-center"
      >
        <div>
          <div className="w-16 h-16 rounded-2xl mx-auto mb-4 flex items-center justify-center text-2xl font-black"
            style={{ background: "linear-gradient(135deg,#8b5cf6,#3b82f6)" }}>
            CX
          </div>
          <h1 className="text-3xl font-bold text-white mb-2">Welcome to CREDITROOT X</h1>
          <p className="text-sm" style={{ color: "hsl(220,10%,55%)" }}>
            Your portable, on-chain financial identity. Get started in 60 seconds.
          </p>
        </div>

        <div className="space-y-4 text-left">
          {steps.map((s, i) => (
            <motion.div
              key={i}
              initial={{ opacity: 0, x: -15 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: i * 0.1 }}
              className="glass-card p-4 flex items-start gap-4"
            >
              <div className="w-10 h-10 rounded-xl flex items-center justify-center text-xl flex-shrink-0"
                style={{ background: "rgba(139,92,246,0.1)" }}>
                {s.icon}
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-xs font-bold font-mono-data" style={{ color: "#a78bfa" }}>Step {i + 1}</span>
                </div>
                <div className="text-sm font-bold text-white mt-0.5">{s.title}</div>
                <div className="text-xs mt-1" style={{ color: "hsl(220,10%,55%)" }}>{s.desc}</div>
              </div>
            </motion.div>
          ))}
        </div>

        <div className="flex flex-col items-center gap-4">
          <ConnectButton label="Connect Wallet to Begin" />
          <Link href="/" className="text-xs hover:underline" style={{ color: "hsl(220,10%,45%)" }}>
            Return to home page
          </Link>
        </div>
      </motion.div>
    </div>
  );
}
