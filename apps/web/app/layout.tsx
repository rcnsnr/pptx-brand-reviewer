import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Zaigo ACME Brand Reviewer",
  description: "Low-noise PPTX brand-compliance review workspace.",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
