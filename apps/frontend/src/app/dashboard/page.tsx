import type { Metadata } from "next";
import { DashboardPage } from "@/components/dashboard/DashboardPage";

export const metadata: Metadata = {
  title: "Dashboard — CREDITROOT X",
  description: "Your decentralized financial identity dashboard. Credit score, loans, attestations, and reputation analytics.",
};

export default function Dashboard() {
  return <DashboardPage />;
}
