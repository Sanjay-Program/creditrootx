import type { Metadata } from "next";
import { HeroSection }    from "@/components/landing/HeroSection";
import { StatsSection }   from "@/components/landing/StatsSection";
import { FeaturesSection} from "@/components/landing/FeaturesSection";
import { HowItWorks }     from "@/components/landing/HowItWorks";
import { Testimonials }   from "@/components/landing/Testimonials";
import { CTASection }     from "@/components/landing/CTASection";
import { Navbar }         from "@/components/layout/Navbar";
import { Footer }         from "@/components/layout/Footer";

export const metadata: Metadata = {
  title: "CREDITROOT X — Decentralized Financial Identity for the Unbanked",
};

export default function Home() {
  return (
    <main className="min-h-screen overflow-x-hidden">
      <Navbar />
      <HeroSection />
      <StatsSection />
      <FeaturesSection />
      <HowItWorks />
      <Testimonials />
      <CTASection />
      <Footer />
    </main>
  );
}
