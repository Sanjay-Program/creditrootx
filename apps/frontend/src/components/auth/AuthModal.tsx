"use client";
/**
 * CREDITROOT X — Auth Modal
 * Guides the user through: Connect Wallet → Sign Message → Authenticated
 */
import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { ConnectButton } from "@rainbow-me/rainbowkit";
import { useAccount } from "wagmi";
import { useAuth } from "@/contexts/AuthContext";

interface AuthModalProps {
  isOpen:   boolean;
  onClose:  () => void;
}

export function AuthModal({ isOpen, onClose }: AuthModalProps) {
  const { address, isConnected }           = useAccount();
  const { login, logout, isLoading, error, isAuthenticated, user, clearError } = useAuth();
  const [step, setStep] = useState<"connect" | "sign" | "done">("connect");

  // Advance step when wallet connects
  useEffect(() => {
    if (isConnected && !isAuthenticated) setStep("sign");
    if (isAuthenticated)                 setStep("done");
    if (!isConnected)                    setStep("connect");
  }, [isConnected, isAuthenticated]);

  const handleSign = async () => {
    await login();
  };

  const handleClose = () => {
    clearError();
    onClose();
  };

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          {/* Backdrop */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={handleClose}
            className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm"
          />

          {/* Modal */}
          <motion.div
            initial={{ opacity: 0, scale: 0.95, y: 20 }}
            animate={{ opacity: 1, scale: 1,    y: 0  }}
            exit={{   opacity: 0, scale: 0.95, y: 20  }}
            transition={{ type: "spring", damping: 20, stiffness: 300 }}
            className="fixed inset-0 z-50 flex items-center justify-center p-4 pointer-events-none"
          >
            <div
              className="pointer-events-auto w-full max-w-md glass-card p-8"
              onClick={(e) => e.stopPropagation()}
            >
              {/* Header */}
              <div className="flex items-center justify-between mb-6">
                <div>
                  <h2 className="text-xl font-bold text-white">Sign In to CREDITROOT X</h2>
                  <p className="text-sm mt-1" style={{ color: "hsl(220,10%,55%)" }}>
                    Your wallet is your identity
                  </p>
                </div>
                <button
                  onClick={handleClose}
                  className="w-8 h-8 rounded-lg flex items-center justify-center transition-colors"
                  style={{ background: "rgba(255,255,255,0.05)", color: "hsl(220,10%,55%)" }}
                >
                  ✕
                </button>
              </div>

              {/* Steps indicator */}
              <div className="flex items-center gap-2 mb-8">
                {["connect", "sign", "done"].map((s, i) => (
                  <div key={s} className="flex items-center gap-2">
                    <div
                      className="w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold transition-all"
                      style={{
                        background: step === s ? "linear-gradient(135deg,#8b5cf6,#3b82f6)"
                                  : (["connect","sign","done"].indexOf(step) > i) ? "rgba(139,92,246,0.3)"
                                  : "rgba(255,255,255,0.05)",
                        color: (step === s || ["connect","sign","done"].indexOf(step) > i) ? "white" : "hsl(220,10%,40%)",
                      }}
                    >
                      {["connect","sign","done"].indexOf(step) > i ? "✓" : i + 1}
                    </div>
                    <span className="text-xs" style={{ color: step === s ? "#a78bfa" : "hsl(220,10%,45%)" }}>
                      {s === "connect" ? "Connect" : s === "sign" ? "Sign" : "Done"}
                    </span>
                    {i < 2 && <div className="flex-1 h-px mx-1" style={{ background: "rgba(255,255,255,0.07)", width: 20 }} />}
                  </div>
                ))}
              </div>

              {/* Step: Connect Wallet */}
              {step === "connect" && (
                <div className="text-center space-y-4">
                  <div className="w-16 h-16 rounded-2xl mx-auto flex items-center justify-center text-3xl mb-4"
                    style={{ background: "rgba(139,92,246,0.1)", border: "1px solid rgba(139,92,246,0.2)" }}>
                    🔗
                  </div>
                  <p className="text-sm" style={{ color: "hsl(220,10%,60%)" }}>
                    Connect your Web3 wallet to access your decentralized credit identity.
                  </p>
                  <div className="flex justify-center">
                    <ConnectButton />
                  </div>
                </div>
              )}

              {/* Step: Sign Message */}
              {step === "sign" && (
                <div className="text-center space-y-4">
                  <div className="w-16 h-16 rounded-2xl mx-auto flex items-center justify-center text-3xl mb-4"
                    style={{ background: "rgba(59,130,246,0.1)", border: "1px solid rgba(59,130,246,0.2)" }}>
                    ✍️
                  </div>
                  <p className="text-sm font-mono" style={{ color: "hsl(220,10%,55%)" }}>
                    {address?.slice(0, 6)}...{address?.slice(-4)}
                  </p>
                  <p className="text-sm" style={{ color: "hsl(220,10%,60%)" }}>
                    Sign a message to verify ownership. This is free — no gas required.
                  </p>

                  {error && (
                    <div className="p-3 rounded-lg text-sm text-red-400"
                      style={{ background: "rgba(239,68,68,0.1)", border: "1px solid rgba(239,68,68,0.2)" }}>
                      {error}
                    </div>
                  )}

                  <button
                    onClick={handleSign}
                    disabled={isLoading}
                    className="w-full btn-primary py-3 rounded-xl disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    {isLoading ? (
                      <span className="flex items-center justify-center gap-2">
                        <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                        Waiting for signature…
                      </span>
                    ) : (
                      "Sign Message →"
                    )}
                  </button>

                  <button onClick={() => { logout(); }} className="text-xs" style={{ color: "hsl(220,10%,45%)" }}>
                    Use a different wallet
                  </button>
                </div>
              )}

              {/* Step: Done */}
              {step === "done" && (
                <div className="text-center space-y-4">
                  <motion.div
                    initial={{ scale: 0 }}
                    animate={{ scale: 1 }}
                    transition={{ type: "spring", damping: 10 }}
                    className="w-16 h-16 rounded-2xl mx-auto flex items-center justify-center text-3xl mb-4"
                    style={{ background: "rgba(16,185,129,0.1)", border: "1px solid rgba(16,185,129,0.2)" }}
                  >
                    ✅
                  </motion.div>
                  <h3 className="text-lg font-bold text-white">
                    Welcome{user?.ens_name ? `, ${user.ens_name}` : ""}!
                  </h3>
                  <p className="text-sm" style={{ color: "hsl(220,10%,60%)" }}>
                    Credit Score:{" "}
                    <span className="font-bold" style={{ color: "#a78bfa" }}>
                      {user?.current_score ?? "—"}
                    </span>
                    {"  "}({user?.score_tier})
                  </p>
                  <button onClick={handleClose} className="w-full btn-primary py-3 rounded-xl">
                    Go to Dashboard →
                  </button>
                </div>
              )}
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}
