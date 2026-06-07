"use client";
import { motion } from "framer-motion";

const FEATURES = [
  {
    icon: "🧠",
    title: "AI Credit Scoring",
    description:
      "XGBoost + Graph Neural Networks analyze 40+ on-chain signals to produce a 300–900 score with full SHAP explainability.",
    tag: "Machine Learning",
    color: "#a78bfa",
  },
  {
    icon: "🪪",
    title: "Soulbound Identity",
    description:
      "ERC-5192 non-transferable NFT anchors your financial identity. One per wallet, forever on-chain.",
    tag: "ERC-5192",
    color: "#60a5fa",
  },
  {
    icon: "💰",
    title: "Undercollateralized Loans",
    description:
      "Borrow up to 110% LTV with score ≥800. Dynamic APY adjusts to your risk profile in real time.",
    tag: "DeFi",
    color: "#34d399",
  },
  {
    icon: "🤝",
    title: "Community Attestations",
    description:
      "Stake CRT to vouch for borrowers. Weighted reputation graph amplifies trusted connections.",
    tag: "Social Trust",
    color: "#fbbf24",
  },
  {
    icon: "🔗",
    title: "Cross-Chain Reputation",
    description:
      "Your credit score is portable across Ethereum, Polygon, and Base — with LayerZero bridges.",
    tag: "Multi-Chain",
    color: "#f472b6",
  },
  {
    icon: "🏛️",
    title: "DAO Governance",
    description:
      "CRT holders vote on lending parameters, scoring weights, and treasury allocations via on-chain governance.",
    tag: "Governance",
    color: "#22d3ee",
  },
  {
    icon: "🛡️",
    title: "Fraud Detection",
    description:
      "Isolation Forest + Graph clustering identifies sybil wallets before loans are issued.",
    tag: "Security",
    color: "#fb923c",
  },
  {
    icon: "📊",
    title: "Explainable AI",
    description:
      "Every score comes with SHAP values and human-readable factor breakdowns. No black boxes.",
    tag: "XAI",
    color: "#818cf8",
  },
];

export function FeaturesSection() {
  return (
    <section className="py-24 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto" id="features">
      <div className="text-center mb-16">
        <motion.p
          initial={{ opacity: 0 }}
          whileInView={{ opacity: 1 }}
          viewport={{ once: true }}
          className="text-sm font-medium uppercase tracking-widest mb-4"
          style={{ color: "#a78bfa" }}
        >
          Protocol Features
        </motion.p>
        <motion.h2
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          className="text-4xl sm:text-5xl font-bold mb-4"
        >
          Infrastructure for{" "}
          <span className="gradient-text">Financial Inclusion</span>
        </motion.h2>
        <motion.p
          initial={{ opacity: 0 }}
          whileInView={{ opacity: 1 }}
          viewport={{ once: true }}
          transition={{ delay: 0.1 }}
          className="text-lg max-w-2xl mx-auto"
          style={{ color: "hsl(220,10%,55%)" }}
        >
          Not just crypto lending. A full-stack decentralized financial identity
          protocol — AI, reputation, governance, and trust infrastructure.
        </motion.p>
      </div>

      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-5">
        {FEATURES.map((feat, i) => (
          <motion.div
            key={feat.title}
            initial={{ opacity: 0, y: 30 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.5, delay: i * 0.06 }}
            className="glass-card-hover p-6 group cursor-default"
          >
            <div className="text-3xl mb-4">{feat.icon}</div>
            <span
              className="badge badge-info mb-3 text-xs"
              style={{ color: feat.color, background: `${feat.color}15`, borderColor: `${feat.color}30` }}
            >
              {feat.tag}
            </span>
            <h3 className="text-base font-semibold mb-2 text-white">{feat.title}</h3>
            <p className="text-sm leading-relaxed" style={{ color: "hsl(220,10%,55%)" }}>
              {feat.description}
            </p>
          </motion.div>
        ))}
      </div>
    </section>
  );
}
