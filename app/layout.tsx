import type { Metadata, Viewport } from "next";
import { Outfit } from "next/font/google";
import "./globals.css";
import { Offline } from "@/components/Offline";
import { BASE } from "@/lib/base";

const outfit = Outfit({ variable: "--font-outfit", subsets: ["latin"] });

export const metadata: Metadata = {
  title: "Mycelia",
  description: "Suggerimenti per il riconoscimento dei funghi da fotografia.",
  manifest: `${BASE}/manifest.webmanifest`,
  appleWebApp: { capable: true, title: "Mycelia", statusBarStyle: "black-translucent" },
};

export const viewport: Viewport = {
  themeColor: "#1B2A22",
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="it" className={`${outfit.variable} h-full antialiased`}>
      <body className="min-h-full">
        {children}
        <Offline />
      </body>
    </html>
  );
}
