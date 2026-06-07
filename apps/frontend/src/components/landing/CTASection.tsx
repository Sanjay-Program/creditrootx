"use client";
import { useState, useEffect } from "react";
import { motion } from "framer-motion";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { ConnectButton } from "@rainbow-me/rainbowkit";
import { useAuth } from "@/contexts/AuthContext";
import { AuthModal } from "@/components/auth/AuthModal";

// ─── Landing CTA Section ────────────────────────────────────────────────────
export function CTASection() {
  return (
    <section className="py-24 px-4 sm:px-6 lg:px-8">
      <motion.div
        initial={{ opacity: 0, y: 30 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true }}
        className="max-w-4xl mx-auto text-center glass-card p-16 relative overflow-hidden"
      >
        <div className="absolute inset-0 pointer-events-none"
          style={{ background: "radial-gradient(ellipse 70% 70% at 50% 50%, rgba(139,92,246,0.08) 0%, transparent 70%)" }}
        />
        <h2 className="text-4xl sm:text-5xl font-bold mb-4 relative z-10">
          Ready to Build Your <span className="gradient-text">Financial Identity?</span>
        </h2>
        <p className="text-lg mb-10 relative z-10" style={{ color: "hsl(220,10%,60%)" }}>
          Join 4,000+ users who have already minted their CreditSoul identity.
          Your wallet history is your credit score.
        </p>
        <div className="flex flex-col sm:flex-row gap-4 justify-center relative z-10">
          <Link href="/dashboard" className="btn-primary text-lg px-10 py-4 rounded-2xl">
            Launch App →
          </Link>
          <Link href="/score" className="btn-secondary text-lg px-10 py-4 rounded-2xl">
            Check Score Free
          </Link>
        </div>
      </motion.div>
    </section>
  );
}

// ─── Global Navbar ──────────────────────────────────────────────────────────
export function Navbar() {
  const [mounted, setMounted]       = useState(false);
  const [authOpen, setAuthOpen]     = useState(false);
  const [scrolled, setScrolled]     = useState(false);
  const pathname                    = usePathname();
  const { isAuthenticated, user, logout } = useAuth();

  useEffect(() => { setMounted(true); }, []);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 10);
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  const navLinks = [
    { href: "/dashboard",  label: "Dashboard"  },
    { href: "/score",      label: "Score"      },
    { href: "/borrow",     label: "Borrow"     },
    { href: "/lend",       label: "Lend"       },
    { href: "/governance", label: "Governance" },
    { href: "/profile",    label: "Profile"    },
  ];

  return (
    <>
      <nav
        className="fixed top-0 left-0 right-0 z-50 px-4 sm:px-6 py-3 transition-all duration-300"
        style={{
          background:    scrolled ? "rgba(10,10,15,0.95)" : "rgba(10,10,15,0.75)",
          backdropFilter: "blur(20px)",
          borderBottom:  "1px solid rgba(255,255,255,0.05)",
        }}
      >
        <div className="max-w-7xl mx-auto flex items-center justify-between">
          {/* Logo */}
          <Link href="/" className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg flex items-center justify-center text-sm font-bold"
              style={{ background: "linear-gradient(135deg,#8b5cf6,#3b82f6)" }}>
              CX
            </div>
            <span className="font-bold text-white">CREDITROOT X</span>
          </Link>

          {/* Nav links */}
          <div className="hidden md:flex items-center gap-1">
            {navLinks.map(({ href, label }) => (
              <Link
                key={href}
                href={href}
                className={`nav-link ${pathname === href ? "active" : ""}`}
              >
                {label}
              </Link>
            ))}
          </div>

          {/* Right side: connect + auth */}
          <div className="flex items-center gap-3">
            {mounted ? (
              <>
                <ConnectButton showBalance={false} chainStatus="icon" />
                {isAuthenticated ? (
                  <div className="flex items-center gap-2">
                    <div className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs"
                      style={{ background: "rgba(139,92,246,0.1)", border: "1px solid rgba(139,92,246,0.2)", color: "#a78bfa" }}>
                      <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                      Score: <strong>{user?.current_score ?? "—"}</strong>
                    </div>
                    <button
                      onClick={logout}
                      className="text-xs px-3 py-1.5 rounded-lg transition-colors"
                      style={{ background: "rgba(255,255,255,0.05)", color: "hsl(220,10%,55%)" }}
                    >
                      Sign Out
                    </button>
                  </div>
                ) : (
                  <button
                    onClick={() => setAuthOpen(true)}
                    className="btn-primary py-2 px-4 text-sm"
                  >
                    Sign In
                  </button>
                )}
              </>
            ) : (
              <div className="w-[100px] h-[36px] bg-white/5 animate-pulse rounded-lg" />
            )}
          </div>
        </div>
      </nav>

      {/* Auth Modal */}
      <AuthModal isOpen={authOpen} onClose={() => setAuthOpen(false)} />
    </>
  );
}

// ─── Footer ──────────────────────────────────────────────────────────────────
export function Footer() {
  return (
    <footer className="py-16 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto"
      style={{ borderTop: "1px solid rgba(255,255,255,0.05)" }}>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-8 mb-10">
        {[
          { title: "Protocol",    links: ["Score", "Borrow", "Lend", "Governance"]          },
          { title: "Developers",  links: ["Docs", "GitHub", "API Reference", "Smart Contracts"] },
          { title: "Community",   links: ["Discord", "Twitter", "Forum", "Blog"]             },
          { title: "Legal",       links: ["Terms", "Privacy", "Audit Reports", "Security"]   },
        ].map((col) => (
          <div key={col.title}>
            <div className="text-xs font-semibold uppercase tracking-widest mb-4"
              style={{ color: "hsl(220,10%,45%)" }}>
              {col.title}
            </div>
            <ul className="space-y-2">
              {col.links.map((link) => (
                <li key={link}>
                  <a href="#" className="text-sm transition-colors hover:text-white"
                    style={{ color: "hsl(220,10%,55%)" }}>
                    {link}
                  </a>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>

      <div className="flex flex-col sm:flex-row justify-between items-center gap-4 pt-8"
        style={{ borderTop: "1px solid rgba(255,255,255,0.05)" }}>
        <p className="text-xs" style={{ color: "hsl(220,10%,40%)" }}>
          © 2026 CREDITROOT X Protocol. All rights reserved.
        </p>
        <div className="flex items-center gap-3">
          <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
          <span className="text-xs" style={{ color: "hsl(220,10%,50%)" }}>
            Sepolia · Polygon Amoy · Base
          </span>
        </div>
      </div>
    </footer>
  );
}
