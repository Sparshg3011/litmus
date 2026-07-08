import { verdictColor } from "./lib";

export function Badge({ verdict }: { verdict: string }) {
  const cls = verdictColor[verdict] ?? "bg-zinc-100 text-zinc-500 border-zinc-200";
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${cls}`}
    >
      <span className="h-1.5 w-1.5 rounded-full bg-current opacity-90" aria-hidden />
      {verdict.replace("_", " ")}
    </span>
  );
}
