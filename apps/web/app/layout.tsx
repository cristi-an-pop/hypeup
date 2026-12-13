import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import "@fontsource-variable/dm-sans";
import "./globals.css";
import "./workspace.css";
import "./landing.css";
import "./data-label.css";

export const metadata: Metadata = {
  title: "HypeUp",
  description: "Brands run events, influencers send videos, and only videos that follow the rules get paid.",
};
export const viewport: Viewport = { themeColor: "#f8f8fc" };

/** Says on every page that the numbers are not real, e.g. "Simulated data" (apps/api/demo_data/README.md). */
const dataLabel = process.env.NEXT_PUBLIC_DATA_LABEL;

export default function RootLayout({ children }: Readonly<{ children: ReactNode }>) {
  return <html lang="en"><body>{dataLabel && <p className="data-label">{dataLabel}</p>}{children}</body></html>;
}
