import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "paper-reproduction-agent",
  description: "an agent that checks whether paper results actually reproduce",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-slate-950 text-slate-200 antialiased">
        <header className="border-b border-slate-800">
          <nav className="mx-auto flex max-w-5xl items-center gap-6 px-6 py-4">
            <Link href="/" className="font-semibold tracking-tight text-slate-100">
              repro-agent
            </Link>
            <Link href="/" className="text-sm text-slate-400 hover:text-slate-200">
              bench
            </Link>
            <Link href="/results" className="text-sm text-slate-400 hover:text-slate-200">
              results
            </Link>
          </nav>
        </header>
        <main className="mx-auto max-w-5xl px-6 py-8">{children}</main>
      </body>
    </html>
  );
}
