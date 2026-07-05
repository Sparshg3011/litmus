export const API = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

export type Claim = {
  method: string;
  metric: string;
  value: number;
  tolerance: number;
  protocol?: string;
};

export type Paper = {
  id: string;
  title: string;
  authors: string;
  claim: Claim;
  latest: { verdict: string; started: string; record: string } | null;
};

export type Summary = {
  reproduced: number;
  total: number;
  extraction_agreement: number;
  papers: Record<
    string,
    { verdict: string; attempts: number; claimed: number; recovered: number | null }
  >;
};

export type Attempt = {
  n: number;
  exit_code: number;
  recovered: number | null;
  verdict: string;
};

export type RunRecord = {
  record: string;
  paper_id: string;
  verdict: string;
  extraction_match: boolean;
  target_value: number;
  tolerance: number;
  attempts: Attempt[];
  started: string;
  seconds: number;
  extracted: { metric: string; value: number; method: string; evidence: string };
};

export const verdictColor: Record<string, string> = {
  reproduced: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
  not_reproduced: "bg-red-500/15 text-red-400 border-red-500/30",
  error: "bg-amber-500/15 text-amber-400 border-amber-500/30",
};
