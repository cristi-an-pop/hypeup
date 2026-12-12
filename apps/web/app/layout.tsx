import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import "./globals.css";

export const metadata: Metadata = {
  title: "HypeUp",
  description: "Brands run events, influencers send videos, and only videos that follow the rules get paid.",
};
export const viewport: Viewport = { themeColor: "#f6f3fd" };

export default function RootLayout({ children }: Readonly<{ children: ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
