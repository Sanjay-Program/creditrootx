"use client";
import { motion } from "framer-motion";

const TESTIMONIALS = [
  {
    quote: "CREDITROOT X gave me access to a $5,000 loan when no bank would. My on-chain repayment history was my credit score.",
    name: "Amara K.",
    location: "Lagos, Nigeria",
    score: 714,
    tier: "Very Good",
    color: "#a78bfa",
  },
  {
    quote: "I used my DeFi yield farming history to qualify. The AI actually understood my financial behavior. Revolutionary.",
    name: "Rajesh M.",
    location: "Bangalore, India",
    score: 802,
    tier: "Exceptional",
    color: "#34d399",
  },
  {
    quote: "As a lender, I earn 12% APY on my USDC deposits with transparent risk pools. The governance model gives me a say.",
    name: "Maria S.",
    location: "São Paulo, Brazil",
    score: null,
    tier: "Lender",
    color: "#60a5fa",
  },
];

export function Testimonials() {
  return (
    <section className="py-24 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto">
      <div className="text-center mb-12">
        <motion.h2
          initial={{ opacity: 0, y: 20 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }}
          className="text-4xl font-bold mb-4"
        >
          Real Stories of{" "}
          <span className="gradient-text">Financial Access</span>
        </motion.h2>
        <p style={{ color: "hsl(220,10%,55%)" }}>
          Building the financial system the world actually needs.
        </p>
      </div>

      <div className="grid md:grid-cols-3 gap-6">
        {TESTIMONIALS.map((t, i) => (
          <motion.div
            key={t.name}
            initial={{ opacity: 0, y: 30 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ delay: i * 0.12 }}
            className="glass-card p-7 flex flex-col gap-5"
          >
            <div className="text-4xl">"</div>
            <p className="text-sm leading-relaxed flex-1" style={{ color: "hsl(220,10%,75%)" }}>
              {t.quote}
            </p>

            <div className="flex items-center justify-between">
              <div>
                <div className="font-semibold text-white text-sm">{t.name}</div>
                <div className="text-xs" style={{ color: "hsl(220,10%,50%)" }}>{t.location}</div>
              </div>
              {t.score ? (
                <div className="text-right">
                  <div className="text-xl font-bold font-mono-data" style={{ color: t.color }}>{t.score}</div>
                  <div className="text-xs" style={{ color: t.color }}>{t.tier}</div>
                </div>
              ) : (
                <span className="badge" style={{ color: t.color, background: `${t.color}15`, border: `1px solid ${t.color}30` }}>
                  {t.tier}
                </span>
              )}
            </div>
          </motion.div>
        ))}
      </div>
    </section>
  );
}
