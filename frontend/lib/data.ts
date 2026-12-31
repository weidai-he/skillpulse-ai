export const pages = {
  overview: [
    "Market Overview",
    "Explore U.S. data and AI job postings, salaries, and skill demand.",
  ],
  geography: [
    "Geographic Intelligence",
    "Compare U.S. state and metropolitan coverage.",
  ],
  skills: [
    "Skill Intelligence",
    "Explore skill mentions, priorities, and relationships.",
  ],
  salaries: [
    "Salary Intelligence",
    "Compare advertised annual salary midpoints in USD.",
  ],
  inflation: [
    "Skill Inflation",
    "Review historical requirements and the limits of trend inference.",
  ],
  roles: [
    "Role Comparison",
    "Compare occupation coverage, pay, and technical requirements.",
  ],
  predictor: [
    "Salary Predictor",
    "Estimate an advertised midpoint using the reviewed research model.",
  ],
  jobs: [
    "Job Explorer",
    "Search historical postings and inspect original source records.",
  ],
  resume: [
    "Resume Intelligence",
    "Compare your skills with requirements in historical postings.",
  ],
  copilot: [
    "AI Career Copilot",
    "Ask research questions and trace supporting evidence.",
  ],
  research: [
    "Research & Methodology",
    "Review the data, methods, and evaluation behind this workspace.",
  ],
} as const;
export type Page = keyof typeof pages;
export const filterKeys = [
  "state",
  "occupation",
  "metro",
  "experience",
  "arrangement",
  "seniority",
  "start",
  "end",
  "source",
  "release",
  "sector",
  "industry",
  "employer",
  "provenance",
  "collected",
] as const;
export type Filters = Partial<Record<(typeof filterKeys)[number], string>>;
export type Count = { count: number; denominator: number; percent: number };
export type Named = Count & { label: string };
export type Skill = Count & {
  skill: string;
  required: Count;
  preferred: Count;
  unspecified: Count;
};
export type Salary = {
  median_midpoint: number | null;
  coverage: Count;
  bands: (Count & { lower: number; upper_exclusive: number })[];
};
export type Group = Named & {
  analyzed: number;
  salary: Salary | null;
  skills: Skill[] | null;
  requirements: { education: Named[] } | null;
};
export type Job = {
  key: string;
  title: string;
  employer: string;
  city: string;
  state: string;
  posted: string;
  occupation: string;
  low: number | null;
  high: number | null;
  skills: string[];
  url: string | null;
};
export type Month = {
  month: string;
  count: number;
  skills: number;
  salary: number | null;
  states: number;
};
export type Dataset = {
  roles: string[];
  snapshot: string;
  is_synthetic: boolean;
  dataset: string;
  postings: number;
  batches: { collected: string }[];
  options: Record<string, string[]>;
  data: {
    summary: { role: Named[]; state: Named[]; analyzed: number };
    dates: string[];
    monthly: Month[];
    employers: number;
    skills: Skill[];
    salary: Salary;
    role: Group[];
    state: Group[];
    metro: Group[];
    experience_band: Group[];
    seniority: Group[];
    clusters: string[][];
    matrix: { labels: string[]; counts: number[][] };
    jobs: Job[];
  };
};
export const num = (n: number) => n.toLocaleString("en-US");
export const money = (n?: number | null) =>
  n == null ? "—" : "$" + num(Math.round(n));
export const date = (v?: string) =>
  v
    ? new Date(v.slice(0, 10) + "T12:00:00Z").toLocaleDateString("en-US", {
        year: "numeric",
        month: "short",
        day: "numeric",
        timeZone: "UTC",
      })
    : "Unavailable";
export const states =
  "AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split(
    " ",
  );
export const stateNames =
  "Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|District of Columbia|Florida|Georgia|Hawaii|Idaho|Illinois|Indiana|Iowa|Kansas|Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|Missouri|Montana|Nebraska|Nevada|New Hampshire|New Jersey|New Mexico|New York|North Carolina|North Dakota|Ohio|Oklahoma|Oregon|Pennsylvania|Rhode Island|South Carolina|South Dakota|Tennessee|Texas|Utah|Vermont|Virginia|Washington|West Virginia|Wisconsin|Wyoming".split(
    "|",
  );
export const full = (code: string) => stateNames[states.indexOf(code)] || code;
export function params(f: Filters, demo: boolean) {
  const p = new URLSearchParams();
  if (demo) p.set("mode", "demo");
  for (const k of filterKeys) if (f[k]) p.set(k, f[k]!);
  return p.toString();
}
export function careerFilters({
  occupation,
  state,
  start,
  end,
  seniority,
  arrangement,
}: Filters) {
  return { occupation, state, start, end, seniority, arrangement };
}
export function quarterize(items: Month[]) {
  const totals = new Map<string, number>();
  for (const m of items) {
    const key = m.month.slice(0, 4) + " Q" + Math.ceil(+m.month.slice(5) / 3);
    totals.set(key, (totals.get(key) || 0) + m.count);
  }
  return Array.from(totals, ([month, count]) => ({ month, count }));
}
export async function api<T>(path: string, body?: object): Promise<T> {
  const r = await fetch(
    "/api/v1/" + path,
    body
      ? {
          method: "POST",
          body: body instanceof File ? body : JSON.stringify(body),
          headers: {
            "Content-Type":
              body instanceof File ? body.type : "application/json",
          },
        }
      : { cache: "no-store" },
  );
  const data = await r.json().catch(() => null);
  if (!r.ok || !data)
    throw new Error(
      typeof data?.detail === "string"
        ? data.detail
        : "The service did not return a usable response.",
    );
  return data;
}
export type Scores = {
  audit: {
    cohorts: {
      version: string;
      n: number;
      employers: number;
      jurisdictions: number;
      role: Record<string, number>;
      industry: Record<string, number>;
      coverage: Record<string, number>;
    }[];
    base_employers: number;
    salary: Record<
      "disclosure" | "annual_range" | "verified_base",
      { n: number }
    >;
    federal: {
      regression_n: number;
      tests: number;
      discoveries: number;
      models: number;
      test_n: number;
      xgb_mae: number;
      median_mae: number;
    };
  };
  ml: {
    selected: string;
    counts: number[];
    test: Record<string, { mae: number; rmse: number; r2: number; n: number }>;
    interval: {
      coverage: number;
      width: number;
      n: number;
      hits: number;
      validated: boolean;
    };
  };
  rag: {
    summary: Record<
      string,
      {
        precision: number;
        recall: number;
        rr: number;
        ndcg: number;
        median_ms: number;
      }
    >;
    k: number;
    details: { hybrid: unknown[] };
  };
  ai: { cases: { passed: boolean }[]; median_ms: number };
  nlp: string;
  configured: boolean;
};
