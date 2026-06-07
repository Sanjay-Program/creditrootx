import type { Metadata, Viewport } from "next";
import "./globals.css";
import { Providers } from "@/components/layout/Providers";
import { Toaster } from "react-hot-toast";

// Font variables are set via CSS @import in globals.css to avoid
// SSR-time network requests to fonts.gstatic.com inside Docker containers
const inter = { variable: "--font-inter" };
const jetbrainsMono = { variable: "--font-mono" };


export const metadata: Metadata = {
  title: {
    default: "CREDITROOT X — Decentralized Financial Identity",
    template: "%s | CREDITROOT X",
  },
  description:
    "AI-powered decentralized credit scoring, soulbound identity, and undercollateralized lending protocol for the globally unbanked. Portable financial reputation across chains.",
  keywords: [
    "DeFi", "credit score", "blockchain", "lending", "soulbound NFT",
    "financial identity", "undercollateralized", "AI credit", "Web3"
  ],
  authors: [{ name: "CREDITROOT X Protocol" }],
  creator: "CREDITROOT X",
  openGraph: {
    type: "website",
    locale: "en_US",
    url: "https://creditrootx.app",
    title: "CREDITROOT X — Decentralized Financial Identity",
    description: "Portable, AI-powered on-chain credit identity for the globally unbanked.",
    siteName: "CREDITROOT X",
  },
  twitter: {
    card: "summary_large_image",
    title: "CREDITROOT X",
    description: "Decentralized Financial Identity Protocol",
    creator: "@creditrootx",
  },
  robots: { index: true, follow: true },
};

export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: dark)",  color: "#0a0a0f" },
    { media: "(prefers-color-scheme: light)", color: "#ffffff" },
  ],
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${inter.variable} ${jetbrainsMono.variable}`} suppressHydrationWarning>
      <body className="bg-background text-foreground antialiased">
        <Providers>
          {children}
          <Toaster
            position="bottom-right"
            toastOptions={{
              style: {
                background: "rgba(15, 15, 25, 0.95)",
                color: "#e2e8f0",
                border: "1px solid rgba(139, 92, 246, 0.3)",
                backdropFilter: "blur(20px)",
                fontFamily: "var(--font-inter)",
              },
            }}
          />
        </Providers>
      </body>
    </html>
  );
}
