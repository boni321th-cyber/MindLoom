import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = {
  title: "MindLoom — Learn anything",
  description: "An adaptive AI teaching platform.",
};
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="bn"><body>{children}</body></html>;
}
