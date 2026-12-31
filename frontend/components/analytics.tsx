import { useState } from "react";
import Link from "next/link";
import { ArrowRight, ExternalLink, Search } from "lucide-react";
import {
  Dataset,
  Filters,
  Group,
  Page,
  num,
  full,
  money,
} from "@/lib/data";
import { Table } from "./table";
import { Stats, ActivityChart, USMap, PayChart } from "./charts";
import { Estimates } from "./study";
function Groups({ title, items }: { title: string; items: Group[] }) {
  return (
    <section className="card">
      <h2>{title}</h2>
      <p className="caption">
        Median annual USD and skill details require five observations per known
        group.
      </p>
      <Table
        label={title}
        headers={[
          "Group",
          "Postings",
          "Share",
          "Pay sample",
          "Median USD",
          "Most mentioned skills",
        ]}
        rows={items.map((g) => [
          full(g.label),
          g.count,
          g.percent + "%",
          g.salary?.coverage.count ?? null,
          money(g.salary?.median_midpoint),
          g.skills
            ?.slice(0, 3)
            .map((s) => s.skill)
            .join(", ") || null,
        ])}
      />
    </section>
  );
}
function Jobs({ d }: { d: Dataset }) {
  const [term, set] = useState("");
  const jobs = d.data.jobs.filter((j) =>
    [j.employer, j.title, j.city, j.state, ...j.skills]
      .join(" ")
      .toLowerCase()
      .includes(term.toLowerCase().trim()),
  );
  return (
    <section className="card">
      <div className="between wrap">
        <h2>{num(jobs.length)} historical postings</h2>
        <label className="search">
          <Search />
          <input
            type="search"
            value={term}
            onChange={(e) => set(e.target.value)}
            placeholder="Title, employer, city, or skill"
            aria-label="Search jobs"
          />
        </label>
      </div>
      <Table
        key={term}
        label="Job listings"
        size={10}
        headers={[
          "Position and employer",
          "Location",
          "Annual USD",
          "Posted",
          "Skills",
        ]}
        rows={jobs.map((j) => [
          {
            value: j.title,
            node: (
              <div className="jobTitle">
                {j.url ? (
                  <a href={j.url} target="_blank" rel="noreferrer">
                    {j.title} <ExternalLink size={13} />
                  </a>
                ) : (
                  j.title
                )}
                <small>{j.employer}</small>
              </div>
            ),
          },
          [j.city, j.state].filter(Boolean).join(", "),
          j.low && j.high
            ? money(j.low) + (j.low !== j.high ? " – " + money(j.high) : "")
            : "Unavailable",
          j.posted,
          j.skills.length
            ? {
                value: j.skills.join(", "),
                node: (
                  <details>
                    <summary>{j.skills.length} skills</summary>
                    {j.skills.join(", ")}
                  </details>
                ),
              }
            : null,
        ])}
      />
    </section>
  );
}
function Roles({ d }: { d: Dataset }) {
  const [chosen, set] = useState(d.data.role.slice(0, 2).map((g) => g.label));
  const roles = d.data.role.filter((g) => chosen.includes(g.label));
  return (
    <>
      <section className="card">
        <h2>Choose roles to compare</h2>
        <p className="caption">
          Unavailable roles have no observations in this selection.
        </p>
        <div className="chips">
          {d.roles.map((r) => (
            <button
              key={r}
              disabled={!d.data.role.some((g) => g.label === r)}
              aria-pressed={chosen.includes(r)}
              onClick={() =>
                set(
                  chosen.includes(r)
                    ? chosen.filter((c) => c !== r)
                    : [...chosen, r],
                )
              }
            >
              {r}
            </button>
          ))}
        </div>
      </section>
      <div className="two">
        {roles.map((g) => (
          <section className="card" key={g.label}>
            <h2>{g.label}</h2>
            <p className="caption">
              {num(g.count)} of {num(d.postings)} ads · {g.percent}%
            </p>
            <h3>Median annual midpoint · {money(g.salary?.median_midpoint)}</h3>
            {g.skills ? (
              <>
                <p className="caption">Top mentions · n = {g.analyzed}</p>
                {g.skills.slice(0, 7).map((s) => (
                  <p key={s.skill} className="between line">
                    {s.skill}
                    <b>{s.count} ads</b>
                  </p>
                ))}
                <h3>Education mentions</h3>
                {g.requirements?.education.map((e) => (
                  <p key={e.label}>
                    {e.label} · {e.count}
                  </p>
                ))}
              </>
            ) : (
              <p>
                Fewer than five observations. Pay and requirement estimates
                withheld.
              </p>
            )}
          </section>
        ))}
      </div>
    </>
  );
}
export function Analytics({
  d,
  page,
  set,
  filters,
  link,
}: {
  d: Dataset;
  page: Page;
  set: (f: Filters) => void;
  filters: Filters;
  link: (p: Page) => string;
}) {
  const x = d.data;
  const map = (
    <USMap
      rows={x.summary.state}
      onPick={(state) =>
        set({ ...filters, state: filters.state === state ? "" : state })
      }
      href={page === "overview" ? link("geography") : undefined}
    />
  );
  if (page === "jobs") return <Jobs d={d} />;
  if (page === "roles") return <Roles d={d} />;
  if (page === "geography")
    return (
      <>
        <div className="two geo">
          {map}
          <section className="card">
            <h2>State coverage</h2>
            <p className="caption">
              {num(d.postings)} postings · Select a state on the map or in
              filters.
            </p>
            {x.summary.state.slice(0, 6).map((s) => (
              <div className="line between" key={s.label}>
                {full(s.label)}
                <b>
                  {s.count} · {s.percent}%
                </b>
              </div>
            ))}
          </section>
        </div>
        <Groups title="State comparisons" items={x.state} />
        {x.metro.some((g) => g.label !== "Unknown") ? (
          <Groups title="Metropolitan areas" items={x.metro} />
        ) : (
          <section className="card">
            <h2>Metropolitan areas unavailable</h2>
            <p>
              These postings have no verified metro identifiers. State totals
              cannot establish metropolitan demand.
            </p>
          </section>
        )}
      </>
    );
  if (page === "salaries")
    return (
      <>
        <div className="two">
          <PayChart pay={x.salary} />
          <section className="card">
            <h2>Advertised salary</h2>
            <h1>{money(x.salary.median_midpoint)}</h1>
            <p>
              Median annual midpoint · {x.salary.coverage.count} usable ranges
              out of {d.postings} ads
            </p>
            <p className="caption">
              These employer ranges may span multiple grades. Pay basis is
              unverified. Actual employee compensation is unknown.
            </p>
          </section>
        </div>
        <Groups title="By state" items={x.state} />
        <Groups title="By seniority" items={x.seniority} />
        {x.experience_band.some((g) => g.label !== "Unknown") ? (
          <Groups title="By experience" items={x.experience_band} />
        ) : (
          <section className="card">
            <h2>Experience levels unavailable</h2>
            <p>Structured years of experience are missing in this selection.</p>
          </section>
        )}
        {!d.is_synthetic &&
          (Object.keys(filters).length ? (
            <p className="notice">
              Reset filters to view adjusted associations for the full study.
            </p>
          ) : (
            <Estimates />
          ))}
      </>
    );
  if (page === "skills")
    return (
      <>
        <section className="card">
          <h2>Skill rankings</h2>
          <p className="caption">
            Counts of postings · n = {x.summary.analyzed}. Priority tags may
            overlap. An unspecified mention does not establish a requirement.
          </p>
          <Table
            label="Skill rankings"
            headers={[
              "Skill",
              "Mentions",
              "Share",
              "Required",
              "Preferred",
              "Unspecified",
            ]}
            rows={x.skills.map((s) => [
              s.skill,
              s.count,
              s.percent + "%",
              s.required.count,
              s.preferred.count,
              s.unspecified.count,
            ])}
          />
        </section>
        <div className="two">
          <section className="card">
            <h2>Co-occurrence heatmap</h2>
            <p className="caption">
              Joint posting counts for the most mentioned skills
            </p>
            <div className="scroll">
              <table className="heat">
                <thead>
                  <tr>
                    <th>Skill</th>
                    {x.matrix.labels.map((s, i) => (
                      <th key={s} title={s}>
                        {i + 1}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {x.matrix.counts.map((r, i) => (
                    <tr key={i}>
                      <th>
                        {i + 1}. {x.matrix.labels[i]}
                      </th>
                      {r.map((n, j) => (
                        <td
                          key={j}
                          title={
                            x.matrix.labels[i] + " + " + x.matrix.labels[j]
                          }
                          style={{
                            background:
                              "color-mix(in srgb,var(--blue) " +
                              (n ? 10 + (40 * n) / x.matrix.counts[0][0] : 0) +
                              "%,var(--panel))",
                          }}
                        >
                          {n}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
          <section className="card">
            <h2>Skill clusters</h2>
            <p className="caption">
              Exploratory groups in frequency order. Each pair appears in at
              least five ads with Jaccard similarity ≥ 0.20.
            </p>
            {x.clusters.length
              ? x.clusters.map((g) => (
                  <div className="line chips" key={g[0]}>
                    {g.map((s) => (
                      <span key={s}>{s}</span>
                    ))}
                  </div>
                ))
              : "Insufficient shared mentions."}
          </section>
        </div>
        <Groups title="Skills by occupation" items={x.role} />
      </>
    );
  return (
    <>
      <Stats d={d} />
      <div className="two wide">
        <ActivityChart items={x.monthly} />
        {map}
      </div>
      <div className="two">
        <section className="card">
          <div className="between">
            <h2>Top skills</h2>
            <Link href={link("skills")}>
              View all <ArrowRight />
            </Link>
          </div>
          <p className="caption">
            Share of {num(x.summary.analyzed)} analyzed postings
          </p>
          {x.skills.slice(0, 6).map((s) => (
            <div className="rank" key={s.skill}>
              <span>{s.skill}</span>
              <div>
                <i style={{ width: s.percent + "%" }} />
              </div>
              <b>{s.percent.toFixed(1)}%</b>
            </div>
          ))}
        </section>
        <PayChart pay={x.salary} />
      </div>
      <section className="card">
        <div className="between">
          <h2>Occupation distribution</h2>
          <Link href={link("roles")}>
            Compare roles <ArrowRight />
          </Link>
        </div>
        {x.summary.role.map((g) => (
          <div key={g.label} className="between line">
            {g.label}
            <b>
              {num(g.count)} · {g.percent}%
            </b>
          </div>
        ))}
      </section>
    </>
  );
}
