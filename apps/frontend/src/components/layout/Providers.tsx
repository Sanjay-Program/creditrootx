"use client";

import { useState } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ThemeProvider } from "next-themes";
import "@rainbow-me/rainbowkit/styles.css";
import { getDefaultConfig, RainbowKitProvider, darkTheme } from "@rainbow-me/rainbowkit";
import { WagmiProvider } from "wagmi";
import { sepolia } from "wagmi/chains";
import { AuthProvider } from "@/contexts/AuthContext";

// Silently suppress Reown Cloud Allowlist console errors on localhost
if (typeof window !== "undefined") {
  const originalError = console.error;
  console.error = (...args: any[]) => {
    const msg = args.map((a) => (a instanceof Error ? a.message : String(a))).join(" ");
    if (msg.includes("cloud.reown.com") || msg.includes("Allowlist") || msg.includes("Origin not found")) return;
    originalError(...args);
  };
  window.addEventListener("unhandledrejection", (event) => {
    const reason = event.reason?.message || String(event.reason);
    if (reason.includes("cloud.reown.com") || reason.includes("Allowlist")) {
      event.preventDefault();
      event.stopImmediatePropagation();
    }
  });
}

const wagmiConfig = getDefaultConfig({
  appName:   "CREDITROOT X",
  projectId: process.env.NEXT_PUBLIC_WALLETCONNECT_ID || "a2588147d3d29a592472d4cfcfcc1234",
  chains:    [sepolia],
  ssr:       true,
});

export function Providers({ children }: { children: React.ReactNode }) {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: { staleTime: 60_000, gcTime: 5 * 60_000, retry: 1 },
        },
      })
  );

  return (
    <WagmiProvider config={wagmiConfig}>
      <QueryClientProvider client={queryClient}>
        <RainbowKitProvider
          theme={darkTheme({
            accentColor:           "#8b5cf6",
            accentColorForeground: "white",
            borderRadius:          "large",
          })}
        >
          <ThemeProvider attribute="class" defaultTheme="dark" enableSystem={false} disableTransitionOnChange>
            <AuthProvider>
              {children}
            </AuthProvider>
          </ThemeProvider>
        </RainbowKitProvider>
      </QueryClientProvider>
    </WagmiProvider>
  );
}
