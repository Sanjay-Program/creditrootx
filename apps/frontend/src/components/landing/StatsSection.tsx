"use client";

import { motion } from "framer-motion";
import { useEffect, useRef, useState } from "react";

const STATS = [
  { value: 4217,       suffix: "+", label: "Identities Created",    color: "#a78bfa" },
  { value: 2400000,    prefix: "$", label: "Total Volume (USDC)",   color: "#60a5fa" },
  { value: 891,        suffix: "+", label: "Loans Issued",          color: "#34d399" },
  { value: 1.8,        suffix: "%", label: "Default Rate",          color: "#fbbf24", decimals: 1 },
  { value: 694,        suffix: "",  label: "Avg Credit Score",      color: "#f472b6" },
  { value: 8432,       suffix: "+", label: "Attestations",          color: "#22d3ee" },
];

function useCountUp(target: number, duration = 2000, decimals = 0) {
  const [count, setCount] = useState(0);
  const ref = useRef(false);

  useEffect(() => {
    if (ref.current) return;
    ref.current = true;
    const start = Date.now();
    const tick  = () => {
      const elapsed = Date.now() - start;
      const progress = Math.min(elapsed / duration, 1);
      const ease = 1 - Math.pow(1 - progress, 4);
      setCount(parseFloat((target * ease).toFixed(decimals)));
      if (progress < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }, [target, duration, decimals]);

  return count;
}

function StatCard({ stat, index }: { stat: typeof STATS[0]; index: number }) {
  const count = useCountUp(stat.value, 2000 + index * 200, stat.decimals);

  const display =
    stat.value >= 1_000_000
      ? `${(count / 1_000_000).toFixed(1)}M`
      : stat.value >= 1_000
      ? `${(count / 1_000).toFixed(count >= 10_000 ? 0 : 1)}k`
      : count.toString();

  return (
    <motion.div
      initial={{ opacity: 0, y: 30 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true }}
      transition={{ duration: 0.5, delay: index * 0.08 }}
      className="stat-card text-center group"
    >
      <div
        className="text-3xl sm:text-4xl font-bold font-mono-data mb-1 transition-colors"
        style={{ color: stat.color }}
      >
        {stat.prefix || ""}{display}{stat.suffix}
      </div>
      <div className="text-sm" style={{ color: "hsl(220,10%,55%)" }}>
        {stat.label}
      </div>
    </motion.div>
  );
}

export function StatsSection() {
  return (
    <section className="py-16 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto">
      <motion.p
        initial={{ opacity: 0 }}
        whileInView={{ opacity: 1 }}
        viewport={{ once: true }}
        className="text-center text-sm font-medium uppercase tracking-widest mb-8"
        style={{ color: "hsl(220,10%,40%)" }}
      >
        Protocol Statistics
      </motion.p>

      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-4">
        {STATS.map((stat, i) => (
          <StatCard key={stat.label} stat={stat} index={i} />
        ))}
      </div>
    </section>
  );
}
