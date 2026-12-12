import { Suspense, type ReactNode } from "react";
import { Shell } from "@/components/shell";

export default function InfluencerLayout({ children }: { children: ReactNode }) {
  return <Suspense><Shell role="INFLUENCER">{children}</Shell></Suspense>;
}
