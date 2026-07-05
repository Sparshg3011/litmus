import { verdictColor } from "./lib";

export function Badge({ verdict }: { verdict: string }) {
  const cls = verdictColor[verdict] ?? "bg-slate-500/15 text-slate-400 border-slate-500/30";
  return (
    <span className={`inline-block rounded-full border px-2.5 py-0.5 text-xs font-medium ${cls}`}>
      {verdict.replace("_", " ")}
    </span>
  );
}
