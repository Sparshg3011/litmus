"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const ring =
  "rounded-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500/40 focus-visible:ring-offset-2 focus-visible:ring-offset-white";

export function Nav() {
  const path = usePathname();
  const benchActive = path === "/" || path.startsWith("/run");
  const resultsActive = path.startsWith("/results");
  const byoActive = path.startsWith("/byo");
  const link = (active: boolean) =>
    `text-sm transition-colors ${active ? "text-indigo-600" : "text-zinc-500 hover:text-zinc-900"} ${ring}`;

  return (
    <nav className="mx-auto flex max-w-5xl items-center gap-6 px-6 py-4">
      <Link href="/" className={`font-semibold tracking-tight text-zinc-900 ${ring}`}>
        litmus
      </Link>
      <Link href="/" className={link(benchActive)}>
        bench
      </Link>
      <Link href="/results" className={link(resultsActive)}>
        results
      </Link>
      <Link href="/byo" className={link(byoActive)}>
        your paper
      </Link>
    </nav>
  );
}
