"use client";
/**
 * CREDITROOT X — Auth Context
 * Provides useAuth() hook for wallet sign-in state across all pages.
 * Flow: Connect Wallet → Request Nonce → Sign Message → Verify → JWT stored
 */
import React, {
  createContext,
  useContext,
  useState,
  useEffect,
  useCallback,
  ReactNode,
} from "react";
import { useAccount, useSignMessage, useDisconnect } from "wagmi";
import { api, UserProfile } from "@/lib/api";

// ─── Types ──────────────────────────────────────────────────────────────────
interface AuthState {
  user:            UserProfile | null;
  jwt:             string | null;
  isAuthenticated: boolean;
  isLoading:       boolean;
  error:           string | null;
  login:           () => Promise<void>;
  logout:          () => void;
  clearError:      () => void;
}

// ─── Context ────────────────────────────────────────────────────────────────
const AuthContext = createContext<AuthState>({
  user:            null,
  jwt:             null,
  isAuthenticated: false,
  isLoading:       false,
  error:           null,
  login:           async () => {},
  logout:          () => {},
  clearError:      () => {},
});

// ─── Provider ────────────────────────────────────────────────────────────────
export function AuthProvider({ children }: { children: ReactNode }) {
  const { address, isConnected } = useAccount();
  const { signMessageAsync }     = useSignMessage();
  const { disconnect }           = useDisconnect();

  const [user,    setUser]    = useState<UserProfile | null>(null);
  const [jwt,     setJwt]     = useState<string | null>(null);
  const [isLoading, setLoading] = useState(false);
  const [error,   setError]   = useState<string | null>(null);

  // Restore JWT from localStorage on mount
  useEffect(() => {
    const stored = localStorage.getItem("crx_token");
    if (stored) {
      setJwt(stored);
      api.getMe()
        .then(setUser)
        .catch(() => {
          // Token expired or invalid — clear it
          localStorage.removeItem("crx_token");
          setJwt(null);
        });
    }
  }, []);

  // Auto-logout when wallet disconnects
  useEffect(() => {
    if (!isConnected && jwt) {
      logout();
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isConnected]);

  const login = useCallback(async () => {
    if (!address) {
      setError("Please connect your wallet first.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      // Step 1: Get nonce from backend
      const { message } = await api.getNonce(address);

      // Step 2: Ask MetaMask to sign it
      const signature = await signMessageAsync({ message });

      // Step 3: Backend verifies signature → issues JWT
      const authRes = await api.verifySignature(address, signature);

      // Step 4: Persist token and load user profile
      localStorage.setItem("crx_token", authRes.access_token);
      setJwt(authRes.access_token);

      const profile = await api.getMe();
      setUser(profile);
    } catch (err: any) {
      const msg = err?.message || "Sign-in failed. Please try again.";
      // Ignore user rejection (they clicked "Cancel" in MetaMask)
      if (!msg.includes("User rejected") && !msg.includes("user rejected")) {
        setError(msg);
      }
    } finally {
      setLoading(false);
    }
  }, [address, signMessageAsync]);

  const logout = useCallback(() => {
    localStorage.removeItem("crx_token");
    setJwt(null);
    setUser(null);
    disconnect();
  }, [disconnect]);

  const clearError = useCallback(() => setError(null), []);

  return (
    <AuthContext.Provider
      value={{
        user,
        jwt,
        isAuthenticated: !!jwt && !!user,
        isLoading,
        error,
        login,
        logout,
        clearError,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

// ─── Hook ────────────────────────────────────────────────────────────────────
export function useAuth(): AuthState {
  return useContext(AuthContext);
}
