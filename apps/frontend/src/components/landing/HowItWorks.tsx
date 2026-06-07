"use client";
import { motion } from "framer-motion";
import Link from "next/link";

const STEPS = [
  {
    step: "01",
    title: "Connect Wallet",
    description:
      "Connect any EVM wallet. Your address becomes the root of your decentralized financial identity.",
    icon: "🔗",
    color: "#a78bfa",
  },
  {
    step: "02",
    title: "Build Credit History",
    description:
      "Our AI engine analyzes your on-chain behavior — DeFi interactions, repayments, DAO participation, and more.",
    icon: "📈",
    color: "#60a5fa",
  },
  {
    step: "03",
    title: "Get Community Vouched",
    description:
      "Trusted community members stake CRT to attest your identity, boosting your score and trust graph.",
    icon: "🤝",
    color: "#34d399",
  },
  {
    step: "04",
    title: "Mint Soulbound NFT",
    description:
      "Receive your ERC-5192 CreditSoul token — your permanent, non-transferable financial passport.",
    icon: "🪪",
    color: "#fbbf24",
  },
  {
    step: "05",
    title: "Access Undercollateralized Loans",
    description:
      "Borrow based on your score. High scorers access uncollateralized loans with dynamic competitive rates.",
    icon: "💰",
    color: "#f472b6",
  },
  {
    step: "06",
    title: "Build Portable Reputation",
    description:
      "Your score and identity bridge across Ethereum, Polygon, and Base — take your financial identity anywhere.",
    icon: "🌐",
    color: "#22d3ee",
  },
];

export function HowItWorks() {
  return (
    <section className="py-24 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto" id="how-it-works">
      <div className="text-center mb-16">
        <motion.p
          initial={{ opacity: 0 }} whileInView={{ opacity: 1 }} viewport={{ once: true }}
          className="text-sm font-medium uppercase tracking-widest mb-4"
          style={{ color: "#34d399" }}
        >
          How It Works
        </motion.p>
        <motion.h2
          initial={{ opacity: 0, y: 20 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }}
          className="text-4xl sm:text-5xl font-bold"
        >
          From Zero to{" "}
          <span className="gradient-text">Credit Identity</span>
        </motion.h2>
      </div>

      <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
        {STEPS.map((step, i) => (
          <motion.div
            key={step.step}
            initial={{ opacity: 0, y: 30 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.5, delay: i * 0.1 }}
            className="glass-card p-6 relative overflow-hidden group"
          >
            {/* Step number watermark */}
            <div
              className="absolute -top-4 -right-4 text-8xl font-black opacity-5 group-hover:opacity-10 transition-opacity"
              style={{ color: step.color }}
            >
              {step.step}
            </div>

            <div className="flex items-center gap-3 mb-4">
              <span className="text-2xl">{step.icon}</span>
              <span
                className="text-xs font-bold tracking-widest"
                style={{ color: step.color }}
              >
                STEP {step.step}
              </span>
            </div>

            <h3 className="text-lg font-semibold text-white mb-2">{step.title}</h3>
            <p className="text-sm leading-relaxed" style={{ color: "hsl(220,10%,55%)" }}>
              {step.description}
            </p>

            <div
              className="absolute bottom-0 left-0 h-0.5 w-0 group-hover:w-full transition-all duration-500"
              style={{ background: `linear-gradient(90deg, ${step.color}, transparent)` }}
            />
          </motion.div>
        ))}
      </div>

      <motion.div
        initial={{ opacity: 0, y: 20 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true }}
        className="text-center mt-12"
      >
        <Link href="/onboard" className="btn-primary text-base px-8 py-4 inline-block">
          Start Building Your Credit Identity →
        </Link>
      </motion.div>
    </section>
  );
}
