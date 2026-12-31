import { useState } from "react";
import { geoPath } from "d3-geo";
import { feature } from "topojson-client";
import type { GeometryCollection, Topology } from "topojson-specification";
import atlas from "us-atlas/states-albers-10m.json";
import {
  AreaChart,
  Area,
  BarChart,
  Bar,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import {
  ArrowUpRight,
  BriefcaseBusiness,
  Layers,
  MapPin,
  Wallet,
  ChevronDown,
} from "lucide-react";
import {
  Dataset,
  Named,
  Month,
  Salary,
  full,
  stateNames,
  states,
  num,
  money,
  quarterize,
} from "@/lib/data";
import Link from "next/link";

const us = atlas as unknown as Topology<{
  states: GeometryCollection<{ name: string }>;
}>;
const shape = geoPath();
const regions = feature(us, us.objects.states)
  .features.map((f) => ({
    code: states[stateNames.indexOf(f.properties.name)],
    path: shape(f) || "",
  }))
  .filter((r) => r.code);
const colors = [
  "#e1e8f3",
  "#b8d6ff",
  "#7eb3ff",
  "#4787ee",
  "#245bca",
  "#163782",
];
function shade(n: number) {
  return colors[
    n === 0 ? 0 : n <= 2 ? 1 : n <= 5 ? 2 : n <= 10 ? 3 : n <= 30 ? 4 : 5
  ];
}
export function USMap({
  rows,
  onPick,
  href,
}: {
  rows: Named[];
  onPick: (code: string) => void;
  href?: string;
}) {
  const [hover, set] = useState("");
  const value = (code: string) =>
    rows.find((r) => r.label === code)?.count || 0;
  return (
    <section className="card mapCard">
      <div className="between">
        <h2>Postings by state</h2>
        {href && (
          <Link className="jump" aria-label="Explore geography" href={href}>
            <ArrowUpRight />
          </Link>
        )}
      </div>
      <div className="mapZone">
        <svg
          viewBox="-4 -5 985 627"
          role="group"
          aria-label="U.S. postings by state and D.C."
        >
          {regions.map(({ code, path }) => (
            <path
              key={code}
              d={path}
              fill={shade(value(code))}
              stroke="var(--panel)"
              strokeWidth="2.4"
              onClick={() => onPick(code)}
              onMouseEnter={() => set(code)}
              onMouseLeave={() => set("")}
            >
              <title>
                {full(code)} · {value(code)} ads
              </title>
            </path>
          ))}
          <g
            onClick={() => onPick("DC")}
            onMouseEnter={() => set("DC")}
            onMouseLeave={() => set("")}
          >
            <path stroke="var(--muted)" strokeWidth="2" d="M828,267 L908,297" />
            <circle
              cx="828"
              cy="267"
              r="7"
              stroke="white"
              strokeWidth="2"
              fill={shade(value("DC"))}
            />
            <text
              x="914"
              y="308"
              fontSize={25}
              fontWeight="650"
              fill="var(--ink)"
            >
              DC
            </text>
          </g>
        </svg>
        {hover && (
          <output>
            {full(hover)} · {value(hover)} ads
          </output>
        )}
      </div>
      <div className="legend">
        {["0", "1–2", "3–5", "6–10", "11–30", "31+"].map((s, i) => (
          <span key={s}>
            <i style={{ background: colors[i] }} />
            {s}
          </span>
        ))}
      </div>
    </section>
  );
}
const grid = (
  <CartesianGrid vertical={false} stroke="var(--line)" strokeDasharray="3 4" />
);
const axis = {
  axisLine: false,
  tickLine: false,
  tick: { fontSize: 11, fill: "var(--muted)" },
  tickMargin: 10,
};
const tip = (
  <Tooltip
    contentStyle={{
      background: "var(--panel)",
      border: "1px solid var(--line)",
      borderRadius: 10,
      fontSize: 12,
      color: "var(--ink)",
    }}
    cursor={{ stroke: "var(--muted)" }}
  />
);
export function ActivityChart({ items }: { items: Month[] }) {
  const [period, set] = useState("Monthly");
  const data = period === "Monthly" ? items : quarterize(items);
  return (
    <section className="card activity">
      <div className="between">
        <h2>Posting activity</h2>
        <label className="select small">
          {period}
          <ChevronDown />
          <select
            aria-label="Time grouping"
            value={period}
            onChange={(e) => set(e.target.value)}
          >
            <option>Monthly</option>
            <option>Quarterly</option>
          </select>
        </label>
      </div>
      <div className="plot">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart
            data={data}
            margin={{ left: -22, top: 10, right: 19, bottom: 7 }}
          >
            <defs>
              <linearGradient id="area" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0" stopColor="#357dff" stopOpacity={0.24} />
                <stop offset="1" stopColor="#357dff" stopOpacity={0.015} />
              </linearGradient>
            </defs>
            {grid}
            <XAxis
              {...axis}
              dataKey="month"
              minTickGap={18}
              interval="preserveStartEnd"
              tickFormatter={(s: string) =>
                s.includes("Q")
                  ? s.slice(5) + " ’" + s.slice(2, 4)
                  : new Date(s + "-02").toLocaleString("en-US", {
                      month: "short",
                      timeZone: "UTC",
                    }) +
                    " ’" +
                    s.slice(2, 4)
              }
            />
            <YAxis {...axis} allowDecimals={false} />
            {tip}
            <Area
              name="Postings"
              dataKey="count"
              type="monotone"
              isAnimationActive={false}
              dot={data.length < 10 ? { r: 3 } : false}
              stroke="var(--blue)"
              strokeWidth={2.6}
              fill="url(#area)"
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}
export function PayChart({ pay }: { pay: Salary }) {
  return (
    <section className="card">
      <div className="between">
        <h2>Salary distribution</h2>
        <small>USD / year</small>
      </div>
      <p className="caption">
        Advertised midpoints · {num(pay.coverage.count)} ranges
      </p>
      {pay.bands.length ? (
        <div className="hist">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={pay.bands}
              margin={{ left: -18, top: 8, bottom: 5, right: 6 }}
            >
              {grid}
              <XAxis
                {...axis}
                dataKey="lower"
                tickFormatter={(n) => "$" + n / 1000 + "k"}
              />
              <YAxis {...axis} allowDecimals={false} />
              <Tooltip
                cursor={false}
                contentStyle={{
                  background: "var(--panel)",
                  borderColor: "var(--line)",
                  borderRadius: 10,
                }}
                labelFormatter={(n) =>
                  money(Number(n)) + " to under " + money(Number(n) + 25000)
                }
              />
              <Bar
                name="Postings"
                dataKey="count"
                fill="#5279f5"
                radius={[5, 5, 0, 0]}
                isAnimationActive={false}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
      ) : (
        <p className="empty">At least five usable salary ranges are needed.</p>
      )}
    </section>
  );
}
export function Stats({ d }: { d: Dataset }) {
  const x = d.data,
    coverage = x.summary.state.filter((s) => s.label.length === 2).length;
  return (
    <div className="stats">
      {(
        [
          [
            "Job postings",
            num(d.postings),
            num(x.employers) + " employers",
            BriefcaseBusiness,
            "#2667eb",
            "count",
          ],
          [
            "Median salary",
            money(x.salary.median_midpoint),
            "Annual USD · n = " + num(x.salary.coverage.count),
            Wallet,
            "#059977",
            "salary",
          ],
          [
            "Unique skills",
            num(x.skills.length),
            "Across " + num(x.summary.analyzed) + " ads",
            Layers,
            "#8552e8",
            "skills",
          ],
          [
            "U.S. jurisdictions",
            num(coverage),
            "50 states + D.C. in scope",
            MapPin,
            "#ea8125",
            "states",
          ],
        ] as const
      ).map(([title, v, note, Icon, color, key]) => (
        <section
          className="card metric"
          key={key}
          style={{ "--accent": color } as React.CSSProperties}
        >
          <div className="metricLabel">
            <i>
              <Icon />
            </i>
            {title}
          </div>
          <strong>{v}</strong>
          <small>{note}</small>
          {x.monthly.length > 1 && (
            <div
              className="spark"
              aria-hidden="true"
              title={
                key === "salary"
                  ? "Monthly medians. Gaps indicate fewer than five ranges."
                  : "Monthly values"
              }
            >
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={x.monthly} accessibilityLayer={false}>
                  <defs>
                    <linearGradient id={key} x1="0" y1="0" x2="0" y2="1">
                      <stop stopColor={color} stopOpacity={0.22} />
                      <stop offset="1" stopColor={color} stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <YAxis hide domain={["dataMin", "dataMax"]} />
                  <Area
                    isAnimationActive={false}
                    dataKey={key}
                    type="monotone"
                    stroke={color}
                    strokeWidth={1.7}
                    fill={"url(#" + key + ")"}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          )}
        </section>
      ))}
    </div>
  );
}
