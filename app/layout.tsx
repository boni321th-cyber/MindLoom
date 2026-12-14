import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "MindLoom — Learn on an interactive board",
  description: "Ask in chat, then learn step by step on an interactive teaching board with optional voice narration.",
  applicationName: "MindLoom",
  viewport: { width: "device-width", initialScale: 1, viewportFit: "cover" },
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="bn"><body>{children}</body></html>;
}
