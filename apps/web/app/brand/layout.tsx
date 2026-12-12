import { Suspense, type ReactNode } from "react";
import { Shell } from "@/components/shell";

export default function BrandLayout({ children }: { children: ReactNode }) {
  return <Suspense><Shell role="BRAND">{children}</Shell></Suspense>;
}
