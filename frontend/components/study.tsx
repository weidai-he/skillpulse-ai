import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Info } from "lucide-react";
import { api, Scores, money, Page, states, full } from "@/lib/data";
import { Table } from "./table";
import { Button } from "./ui/button";

type Estimate = {
  skill: string;
  association_pct: number;
  ci95_pct: number[];
  bh_q: number;
  with: number;
};
type Report<T> = { scope: string; result: T };
type Year = {
  role: string;
  year: number;
  n: number;
  mean_required: number;
  median_required: number;
  mentions: Record<string, number>;
  required_by_skill: Record<string, number>;
};
type Prediction = {
  predicted_advertised_salary_usd: number;
  interval_90_usd: number[] | null;
  model_version: string;
  contributions_usd: Record<string, number>;
  shap_reference_usd: number;
  remaining_contribution_usd: number;
  limitations: string[];
};
function Data<T>({
  path,
  children,
}: {
  path: string;
  children: (x: T) => React.ReactNode;
}) {
  const q = useQuery({ queryKey: [path], queryFn: () => api<T>(path) });
  if (q.isError)
    return (
      <div className="notice" role="alert">
        {q.error.message}
        <button onClick={() => q.refetch()}>Retry</button>
      </div>
    );
  return q.data ? (
    <>{children(q.data)}</>
  ) : (
    <div role="status" className="skeleton" aria-label="Loading research" />
  );
}
export function Estimates() {
  return (
    <Data<
      Report<{ n: number; covariance: string; estimates: Estimate[] }>
    > path="statistics/salary">
      {({ result: m, scope }) => (
        <section className="card">
          <h2>Adjusted salary associations</h2>
          <p className="caption">
            {scope} Data Scientist · n = {m.n} · {m.covariance} covariance
          </p>
          <Table
            label="Adjusted estimates"
            headers={[
              "Skill",
              "Ads with skill",
              "Association",
              "95% interval",
              "Adjusted p",
            ]}
            rows={m.estimates.map((r) => [
              r.skill,
              r.with,
              r.association_pct.toFixed(2) + "%",
              r.ci95_pct.map((x) => x.toFixed(2) + "%").join(" to "),
              +r.bh_q.toFixed(4),
            ])}
          />
          <p className="caption">
            OLS on log annual midpoints controls for other skills, period,
            geography, description length, degree and duration mentions.
            Coefficients use 100 × (exp(β) − 1). Intervals are pointwise.
            Benjamini–Hochberg correction at 5% retained{" "}
            {m.estimates.filter((r) => r.bh_q <= 0.05).length} of{" "}
            {m.estimates.length} tests. These associations do not establish
            causation.
          </p>
        </section>
      )}
    </Data>
  );
}
function History() {
  return (
    <Data<
      Report<{ trend_inference: string; annual: Year[] }>
    > path="statistics/skills">
      {({ result: r, scope }) => (
        <>
          <div className="notice">
            <Info />
            <div>
              <h2>Insufficient evidence for skill inflation</h2>Emerging and
              declining skill classifications are {r.trend_inference}. Changes
              in the sample may explain differences.
            </div>
          </div>
          <section className="card">
            <h2>Required skills per posting</h2>
            <p className="caption">{scope}</p>
            <Table
              label="Yearly coverage"
              headers={[
                "Occupation",
                "Year",
                "Postings",
                "Mean tags",
                "Median tags",
              ]}
              rows={r.annual.map((y) => [
                y.role,
                y.year,
                y.n,
                +y.mean_required.toFixed(3),
                y.median_required,
              ])}
            />
          </section>
          <section className="card">
            <h2>Historical skill mentions</h2>
            <p className="caption">
              Ads with a mention / ads tagged required. Each column uses its own
              sample.
            </p>
            <Table
              label="Historical mentions"
              headers={[
                "Skill",
                ...r.annual.map((y) => y.year + " · n = " + y.n),
              ]}
              rows={Object.keys(r.annual[0]?.mentions || {}).map((k) => [
                k,
                ...r.annual.map(
                  (y) => y.mentions[k] + " / " + y.required_by_skill[k],
                ),
              ])}
            />
          </section>
        </>
      )}
    </Data>
  );
}
const options = [
  "Python",
  "SQL",
  "R",
  "Machine learning",
  "Data visualization",
  "Tableau",
  "SAS",
  "Natural language processing",
  "AWS",
  "Spark",
  "Statistics",
  "Regression",
];
function Predictor({ s }: { s: Scores }) {
  const [busy, set] = useState(false),
    [error, fail] = useState(""),
    [result, show] = useState<Prediction>();
  async function run(form: HTMLFormElement) {
    const f = new FormData(form);
    set(true);
    fail("");
    show(undefined);
    try {
      show(
        (
          await api<{ prediction: Prediction }>("career/prediction", {
            target: "proxy",
            occupation: "Data Scientist",
            state: f.get("state"),
            quarter: Number(f.get("quarter")),
            degree: f.has("degree"),
            skills: f.getAll("skill"),
          })
        ).prediction,
      );
    } catch (e) {
      fail((e as Error).message);
    } finally {
      set(false);
    }
  }
  return (
    <>
      <div className="notice">
        <Info />
        Research proxy only. Compensation basis is unknown. No validated
        base-pay model is available.
      </div>
      <div className="two">
        <section className="card">
          <h2>Posting details</h2>
          <form
            onChange={() => {
              show(undefined);
              fail("");
            }}
            onSubmit={(e) => {
              e.preventDefault();
              run(e.currentTarget);
            }}
          >
            <fieldset disabled={busy || !s.configured}>
              <label>
                Occupation
                <select disabled>
                  <option>Data Scientist</option>
                </select>
              </label>
              <div className="pair">
                <label>
                  State
                  <select defaultValue="DC" name="state">
                    {states.map((x) => (
                      <option key={x} value={x}>
                        {full(x)}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Quarter
                  <select name="quarter">
                    {[1, 2, 3, 4].map((q) => (
                      <option value={q} key={q}>
                        Q{q}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
              <label className="check">
                <input type="checkbox" name="degree" defaultChecked /> Degree
                mentioned
              </label>
              <h3>Technical skills</h3>
              <div className="chips">
                {options.map((o) => (
                  <label className="toggle" key={o}>
                    <input
                      type="checkbox"
                      name="skill"
                      value={o}
                      defaultChecked={["Python", "SQL"].includes(o)}
                    />
                    {o}
                  </label>
                ))}
              </div>
              <Button className="primary">
                {busy ? "Estimating…" : "Estimate midpoint"}
              </Button>
            </fieldset>
            {!s.configured && (
              <p>The reviewed artifact is not configured on this server.</p>
            )}
            {error && <p role="alert">{error}</p>}
          </form>
        </section>
        <section className="card">
          <h2>Estimated annual midpoint</h2>
          {result ? (
            <>
              <h1>{money(result.predicted_advertised_salary_usd)}</h1>
              <p>
                USD ·{" "}
                {result.interval_90_usd
                  ? result.interval_90_usd.map(money).join(" – ")
                  : "Prediction interval withheld"}
              </p>
              <h3>SHAP contributions</h3>
              <p className="caption">
                Reference {money(result.shap_reference_usd)} · predictive, not
                causal
              </p>
              {Object.entries({
                ...result.contributions_usd,
                Other: result.remaining_contribution_usd,
              }).map(([k, v]) => (
                <div key={k} className="line between">
                  {k.replaceAll("_", " ")}
                  <b>
                    {v >= 0 ? "+" : ""}
                    {money(v)}
                  </b>
                </div>
              ))}
              <small>Model {result.model_version.slice(0, 12)}</small>
              {result.limitations.map((l) => (
                <p key={l} className="caption">
                  {l}
                </p>
              ))}
            </>
          ) : (
            <p className="caption">
              Run an estimate to see individual feature contributions. Inputs
              with insufficient training support will be rejected.
            </p>
          )}
        </section>
      </div>
    </>
  );
}
function Performance({ ml }: { ml: Scores["ml"] }) {
  return (
    <section className="card">
      <h2>Salary model evaluation</h2>
      <p className="caption">
        USAJOBS · 2024 development, 2025 holdout · n = {ml.counts[3]} · Selected
        by validation MAE: {ml.selected.toUpperCase()}
      </p>
      <Table
        label="Model errors"
        headers={["Model", "MAE (USD)", "RMSE (USD)", "R²"]}
        rows={Object.entries(ml.test).map(([k, m]) => [
          k,
          Math.round(m.mae),
          Math.round(m.rmse),
          +m.r2.toFixed(3),
        ])}
      />
      <p className="caption">
        The nominal 90% interval covered {ml.interval.hits}/{ml.interval.n} ads
        with width {money(ml.interval.width)}.{" "}
        {ml.interval.validated
          ? "Validated."
          : "Insufficient evidence for release."}
      </p>
    </section>
  );
}
function Evidence({ audit }: { audit: Scores["audit"] }) {
  const [f, p, c] = audit.cohorts;
  const stats = audit.federal;
  const format = (n: number, total: number) =>
    `${n}/${total} (${((100 * n) / total).toFixed(1)}%)`;
  return (
    <>
      <section className="card prose">
        <h2>Reviewed sample · {c.n} U.S. advertisements</h2>
        <p>
          Fixed release · Workspace filters do not apply. Federal announcements
          account for {format(f.n, c.n)} and private listings for{" "}
          {format(p.n, c.n)}. These shares describe the sample only.
        </p>
        <Table
          label="Dataset coverage"
          headers={[
            "Version",
            "Ads",
            "Employer labels",
            "Jurisdictions",
            "Missing state",
          ]}
          rows={audit.cohorts.map((g) => [
            g.version,
            g.n,
            g.employers,
            g.jurisdictions,
            g.coverage["Missing state"],
          ])}
        />
        <p>
          Stapply’s Greenhouse and Lever metadata cover{" "}
          {Object.keys(p.industry).length} private industry groups. Machine
          learning engineers account for{" "}
          {format(p.role["Machine Learning Engineer"], p.n)} private ads. Data
          scientists account for {format(f.role["Data Scientist"], f.n)} federal
          ads. Sector, source and collection period differ together.
        </p>
      </section>
      <section className="card prose">
        <h2>What the pay fields support</h2>
        <p>
          Private ads with USD bounds · {format(audit.salary.disclosure.n, p.n)}
          . Annualizable · {format(audit.salary.annual_range.n, p.n)}. A single
          usable midpoint ·{" "}
          {format(p.coverage["Single usable annualized range"], p.n)}.
        </p>
        <p>
          Only {format(audit.salary.verified_base.n, p.n)} explicitly identify
          annual base pay across {audit.base_employers} employers. Federal
          ranges have unknown pay basis. No sector pay gap or retrained model is
          reported.
        </p>
        <p>
          Private descriptions were excluded under the source terms. Skill
          extraction, matching and retrieval results remain federal. A single
          private snapshot cannot establish historical skill inflation.
        </p>
      </section>
      <section className="card prose">
        <h2>Original federal findings · {f.version}</h2>
        <p>
          Across {stats.regression_n} Data Scientist ads, {stats.discoveries} of{" "}
          {stats.tests} skill associations met the 5% false discovery threshold.
          This observational analysis cannot identify causal returns.
        </p>
        <p>
          Among {stats.models} comparisons, validation selected XGBoost. Test
          MAE was {money(stats.xgb_mae)} versus {money(stats.median_mae)} for
          the global median on {stats.test_n} held-out ads. The target was the
          advertised midpoint. Base salary prediction remains unavailable.
        </p>
      </section>
    </>
  );
}
export function Study({ page }: { page: Page }) {
  if (page === "inflation") return <History />;
  return (
    <Data<Scores> path="analytics/evaluations">
      {(s) => (
        <>
          {page === "predictor" ? (
            <Predictor s={s} />
          ) : (
            <>
              <Evidence audit={s.audit} />
              <section className="card prose">
                <h2>Federal sources and collection</h2>
                <p>
                  <a href="https://developer.usajobs.gov/api-reference/get-api-historicjoa">
                    USAJOBS historical announcements
                  </a>{" "}
                  and announcement text, federal series 1560. Eight 2024–25
                  quarters were screened for U.S. eligibility, target titles and
                  exact or near duplicates. This convenience sample
                  overrepresents federal Data Scientists. It cannot measure
                  national hiring.
                </p>
                <p>
                  Salary summaries require five usable observations. Official
                  BLS CPI-U benchmarks are separate from nominal posting ranges.
                  Synthetic generator records are isolated from research.
                </p>
              </section>
              <section className="card prose">
                <h2>NLP evaluation</h2>
                {s.nlp
                  .split("\n\n")
                  .filter((t) => t && !t.startsWith("#"))
                  .map((t, i) =>
                    t.startsWith("|") ? (
                      <div className="scroll" key={i}>
                        <table>
                          <tbody>
                            {t
                              .trim()
                              .split("\n")
                              .filter((v) => !v.startsWith("| ---"))
                              .map((row) => (
                                <tr key={row}>
                                  {row
                                    .split("|")
                                    .slice(1, -1)
                                    .map((cell, j) => (
                                      <td key={j}>{cell}</td>
                                    ))}
                                </tr>
                              ))}
                          </tbody>
                        </table>
                      </div>
                    ) : (
                      <p key={i}>
                        {t
                          .replaceAll("**", "")
                          .replace(/\[([^\]]+)\]\([^)]+\)/g, "$1")}
                      </p>
                    ),
                  )}
              </section>
              <Estimates />
            </>
          )}
          <Performance ml={s.ml} />
          {page === "research" && (
            <section className="card">
              <h2>Federal retrieval and copilot evaluation</h2>
              <p className="caption">
                PostgreSQL via PGlite · {s.rag.details.hybrid.length} queries ·
                K = {s.rag.k}. Automated skill tags, human relevance review
                pending.
              </p>
              <Table
                label="Retrieval results"
                headers={[
                  "Method",
                  "Precision",
                  "Recall",
                  "MRR",
                  "NDCG",
                  "Median ms",
                ]}
                rows={Object.entries(s.rag.summary).map(([k, r]) => [
                  k,
                  ...[r.precision, r.recall, r.rr, r.ndcg, r.median_ms].map(
                    (v) => +v.toFixed(3),
                  ),
                ])}
              />
              <p>
                {s.ai.cases.filter((t) => t.passed).length}/{s.ai.cases.length}{" "}
                authored checks passed. Median latency{" "}
                {s.ai.median_ms.toFixed(1)} ms. Includes unsupported questions
                and fictional resumes.
              </p>
            </section>
          )}
        </>
      )}
    </Data>
  );
}
