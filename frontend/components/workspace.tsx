"use client";
import { useEffect, useState, useRef } from "react";
import Link from "next/link";
import { usePathname, useSearchParams, useRouter } from "next/navigation";
import {
  QueryClient,
  QueryClientProvider,
  useQuery,
} from "@tanstack/react-query";
import {
  Activity,
  LayoutDashboard,
  Map,
  Layers3,
  Wallet,
  TrendingUp,
  GitCompareArrows,
  Calculator,
  BriefcaseBusiness,
  FileUser,
  Sparkles,
  BookOpen,
  PanelLeft,
  ChevronRight,
  Moon,
  Sun,
  Menu,
  Database,
  Download,
  CalendarDays,
  MapPin,
  SlidersHorizontal,
  ChevronDown,
  X,
  CircleHelp,
  RefreshCw,
  FlaskConical,
  Check,
} from "lucide-react";
import {
  api,
  Page,
  pages,
  params,
  states,
  full,
  filterKeys,
  Dataset,
  Filters,
  date,
} from "@/lib/data";
import { Button } from "./ui/button";
import { Analytics } from "./analytics";
import { Tools } from "./tools";
import { Study } from "./study";
const icons = [
  LayoutDashboard,
  Map,
  Layers3,
  Wallet,
  TrendingUp,
  GitCompareArrows,
  Calculator,
  BriefcaseBusiness,
  FileUser,
  Sparkles,
  BookOpen,
];
const sections = Object.keys(pages) as Page[];
function href(p: Page, q: string) {
  return (p === "overview" ? "/" : "/" + p) + (q ? "?" + q : "");
}
export default function Workspace() {
  const [client] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            retry: false,
            staleTime: 90000,
            refetchOnWindowFocus: false,
          },
        },
      }),
  );
  return (
    <QueryClientProvider client={client}>
      <Shell />
    </QueryClientProvider>
  );
}
function Shell() {
  const router = useRouter(),
    path = usePathname(),
    qs = useSearchParams();
  const page = (path.slice(1) || "overview") as Page;
  const [collapsed, setCollapsed] = useState(false),
    [dark, setDark] = useState(false),
    [open, setOpen] = useState(false);
  useEffect(() => {
    // Read browser preferences after hydration so server and client markup agree.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setDark(localStorage.theme === "dark");
    setCollapsed(localStorage.collapsed === "1");
  }, []);
  const demo = qs.get("mode") === "demo";
  const filters: Filters = Object.fromEntries(
    filterKeys.filter((k) => qs.get(k)).map((k) => [k, qs.get(k)]),
  );
  const query = params(filters, demo);
  const expanded =
    !demo && filters.release && filters.release !== "federal-1560-2024-25";
  const fixed = ["predictor", "research", "inflation"].includes(page);
  const career = page === "resume" || page === "copilot";
  const scoped = !fixed && !(demo && career);
  const section = career ? "overview" : page;
  const result = useQuery({
    queryKey: ["workspace", query, section],
    enabled: scoped,
    queryFn: () =>
      api<Dataset>(
        "analytics/workspace?dataset=federal-1560-2024-25&section=" +
          section +
          "&" +
          query,
      ),
  });
  const d = result.data;
  const update = (f: Filters) =>
    router.replace(href(page, params(f, demo)), { scroll: false });
  const mode = () => router.replace(href(page, params({}, !demo)));
  const link = (p: Page) => href(p, query);
  const [title, desc] = pages[page];
  useEffect(() => {
    document.title = title + " | SkillPulse AI";
  }, [title]);
  function download() {
    const el = document.createElement("a");
    el.download =
      "skillpulse-" + page + "-" + (demo ? "demo" : "research") + ".json";
    el.href = URL.createObjectURL(
      new Blob([JSON.stringify(d, null, 2)], { type: "application/json" }),
    );
    el.click();
    setTimeout(() => URL.revokeObjectURL(el.href), 2000);
  }
  const blocked = demo && (career || fixed);
  const hasFilters = !!Object.keys(filters).length;
  return (
    <div
      className={
        "shell " +
        (dark ? "dark " : "") +
        (collapsed ? "slim " : "") +
        (open ? "opened" : "")
      }
      onKeyDown={(e) => {
        if (e.key === "Escape") setOpen(false);
      }}
    >
      <a className="skip" href="#content">
        Skip to content
      </a>
      {open && (
        <button
          aria-label="Close menu"
          className="shade"
          onClick={() => setOpen(false)}
        />
      )}
      <aside>
        <Link
          href={link("overview")}
          className="brand"
          aria-label="SkillPulse AI"
        >
          <b>
            <Activity size={24} strokeWidth={2.5} />
          </b>
          <span>
            SkillPulse <em>AI</em>
          </span>
        </Link>
        <nav>
          {["Market intelligence", "Career tools", "Resources"].map(
            (group, i) => (
              <div key={group}>
                <p>{group}</p>
                {sections.slice([0, 6, 10][i], [6, 10, 11][i]).map((p) => {
                  const Icon = icons[sections.indexOf(p)];
                  const name =
                    p === "geography"
                      ? "U.S. Geography"
                      : p === "research"
                        ? "Methodology"
                        : pages[p][0];
                  return (
                    <Link
                      key={p}
                      title={name}
                      aria-label={name}
                      aria-current={page === p ? "page" : undefined}
                      onClick={() => setOpen(false)}
                      href={link(p)}
                    >
                      <Icon />
                      <span>{name}</span>
                    </Link>
                  );
                })}
              </div>
            ),
          )}
        </nav>
        <div className="sideFoot">
          <Database />
          <span>
            {demo
              ? "Synthetic generator"
              : expanded
                ? "Selected release"
                : "USAJOBS archive"}
            <small>
              {demo
                ? "Demonstration only"
                : expanded
                  ? filters.release
                  : "U.S. federal postings"}
            </small>
          </span>
        </div>
      </aside>
      <div className="main">
        <header>
          <button
            className="desktop icon"
            aria-label={collapsed ? "Expand navigation" : "Collapse navigation"}
            onClick={() => {
              localStorage.collapsed = collapsed ? "0" : "1";
              setCollapsed(!collapsed);
            }}
          >
            <PanelLeft />
          </button>
          <button
            className="mobile icon"
            aria-label="Open navigation"
            aria-expanded={open}
            onClick={() => setOpen(true)}
          >
            <Menu />
          </button>
          <i className="divider" />
          <span className="desktop">Workspace</span>
          <ChevronRight className="desktop" />
          <b className="crumb">{title}</b>
          <div className="actions">
            <label className={"mode " + (demo ? "amber" : "")}>
              <i />
              {demo ? "Synthetic data" : "Research data"}
              <ChevronDown />
              <select
                aria-label="Data mode"
                value={demo ? "demo" : "research"}
                onChange={mode}
              >
                <option value="research">Research data</option>
                <option value="demo">Synthetic data</option>
              </select>
            </label>
            <i className="divider" />
            <button
              className="icon"
              aria-label={dark ? "Light mode" : "Dark mode"}
              onClick={() => {
                localStorage.theme = dark ? "light" : "dark";
                setDark(!dark);
              }}
            >
              {dark ? <Sun /> : <Moon />}
            </button>
            <Link
              className="desktop icon"
              aria-label="Research help"
              href={link("research")}
            >
              <CircleHelp />
            </Link>
          </div>
        </header>
        <main id="content">
          <div className="headline">
            <div>
              <h1>{title}</h1>
              <p>{desc}</p>
            </div>
            {scoped && !career && (
              <Button disabled={!d} onClick={download} className="primary">
                <Download />
                Export<span className="desktop">data</span>
              </Button>
            )}
          </div>
          {demo && (
            <div className="notice">
              <FlaskConical />
              {blocked
                ? "This tool uses research evidence only."
                : "Synthetic demonstration. These records do not represent actual hiring."}
              <button onClick={mode}>Use research data</button>
            </div>
          )}
          {!demo && fixed && page !== "research" && (
            <p className="scope">
              Fixed federal-1560-2024-25 research release · Workspace filters do
              not apply here.
            </p>
          )}
          {scoped && <FilterBar data={d} filters={filters} set={update} />}
          {expanded && scoped && (
            <p className="scope">
              Stapply metadata snapshot · Private descriptions and skill labels
              unavailable. Pay summaries exclude multiple tiers and unknown
              periods. Posting dates are source reported. Historical federal and
              current private samples are not comparable over time.
            </p>
          )}
          {scoped && result.isLoading && (
            <div
              role="status"
              aria-label="Loading analytics"
              className="skeleton"
            />
          )}
          {scoped && result.isError && (
            <section role="alert" className="empty">
              <h2>Market data unavailable</h2>
              <p>{result.error.message}</p>
              <button onClick={() => result.refetch()}>
                <RefreshCw />
                Retry
              </button>
              <button onClick={mode}>Switch data mode</button>
            </section>
          )}
          {scoped &&
            d &&
            (d.postings === 0 ? (
              <section className="empty">
                <h2>No postings in this sample</h2>
                <p>
                  {hasFilters
                    ? "Try a wider date range or remove filters."
                    : "Load the selected dataset or switch data mode."}
                </p>
                {hasFilters && (
                  <button onClick={() => update({})}>Reset filters</button>
                )}
              </section>
            ) : career ? (
              expanded ||
              filters.sector ||
              filters.industry ||
              filters.employer ||
              filters.provenance ||
              filters.collected ||
              filters.metro ||
              filters.experience ||
              (filters.source && filters.source !== "usajobs") ? (
                <section className="empty">
                  Career search cannot apply this selection.{" "}
                  <button onClick={() => update({})}>Clear filters</button>
                </section>
              ) : (
                <Tools key={page + query} page={page} filters={filters} />
              )
            ) : (
              <Analytics
                key={page + query}
                page={page}
                d={d}
                set={update}
                filters={filters}
                link={link}
              />
            ))}
          {!blocked && fixed && <Study page={page} />}
          {scoped && d && (
            <footer>
              {demo
                ? "Synthetic demonstration"
                : expanded
                  ? d.dataset
                  : "USAJOBS · Historical federal sample"}{" "}
              · n = {d.postings.toLocaleString("en-US")}{" "}
              {d.data.dates.length > 0 &&
                " · " + d.data.dates.map(date).join(" – ")}
              {!demo && " · Collected " + date(d.batches.at(-1)?.collected)}
              <br />
              {!demo &&
                "Observed advertisements only. Coverage does not represent total U.S. employment."}
            </footer>
          )}
        </main>
      </div>
    </div>
  );
}
function FilterBar({
  data,
  filters: f,
  set,
}: {
  data?: Dataset;
  filters: Filters;
  set: (v: Filters) => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [draft, change] = useState(f);
  const active = Object.keys(f).filter(
    (k) => !["state", "occupation", "start", "end"].includes(k),
  ).length;
  const fields = {
    release: "Dataset version",
    sector: "Sector",
    industry: "Industry",
    employer: "Employer",
    provenance: "Salary provenance",
    collected: "Collection date",
    metro: "Metropolitan area",
    experience: "Experience",
    seniority: "Seniority",
    arrangement: "Work arrangement",
    source: "Data source",
  } as const;
  function more() {
    change(f);
    dialog.current?.showModal();
  }
  return (
    <div className="filterbar">
      {(["occupation", "state"] as const).map((k) => (
        <label className="select" key={k}>
          {k === "state" ? <MapPin /> : <BriefcaseBusiness />}
          <span>
            {f[k]
              ? k === "state"
                ? full(f[k]!)
                : f[k]
              : k === "state"
                ? "All states"
                : "All occupations"}
          </span>
          <ChevronDown />
          <select
            aria-label={k === "state" ? "State" : "Occupation"}
            value={f[k] || ""}
            onChange={(e) => set({ ...f, [k]: e.target.value })}
          >
            <option value="">All {k}s</option>
            {(k === "state" ? states : data?.roles || []).map((o) => (
              <option key={o} value={o}>
                {k === "state" ? full(o) : o}
              </option>
            ))}
          </select>
        </label>
      ))}
      <button onClick={more}>
        <CalendarDays />
        {f.start || f.end
          ? (f.start || "Start") + " – " + (f.end || "End")
          : "All dates"}
        <ChevronDown />
      </button>
      <button onClick={more}>
        <SlidersHorizontal />
        More filters{active > 0 && " (" + active + ")"}
      </button>
      {Object.keys(f).length > 0 && (
        <button className="textBtn" onClick={() => set({})}>
          Reset
        </button>
      )}
      {data && !data.is_synthetic && (
        <span className="fresh">
          <RefreshCw />
          Updated {date(data.batches.at(-1)?.collected)}
        </span>
      )}
      <dialog ref={dialog} aria-label="Filters">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            set(draft);
            dialog.current?.close();
          }}
        >
          <div className="between">
            <h2>Filter postings</h2>
            <button
              type="button"
              className="icon"
              aria-label="Close"
              onClick={() => dialog.current?.close()}
            >
              <X />
            </button>
          </div>
          <div className="pair">
            {(["start", "end"] as const).map((k) => (
              <label key={k}>
                {k === "start" ? "From" : "Through"}
                <input
                  type="date"
                  value={draft[k] || ""}
                  onChange={(e) => change({ ...draft, [k]: e.target.value })}
                />
              </label>
            ))}
          </div>
          {(Object.keys(fields) as (keyof typeof fields)[]).map((k) => {
            const opts =
              data?.options[k === "experience" ? "experience_band" : k] || [];
            const disabled = !opts.some((v) => v !== "Unknown");
            return (
              <label key={k}>
                {fields[k]}
                <select
                  value={draft[k] || ""}
                  disabled={disabled}
                  onChange={(e) =>
                    change(
                      k === "release"
                        ? { release: e.target.value }
                        : { ...draft, [k]: e.target.value },
                    )
                  }
                >
                  <option value="">
                    {disabled
                      ? "Unavailable in this dataset"
                      : k === "release"
                        ? "Federal archive (default)"
                        : "All"}
                  </option>
                  {opts.map((o) => (
                    <option key={o} value={o}>
                      {o === "usajobs" ? "USAJOBS" : o}
                    </option>
                  ))}
                </select>
              </label>
            );
          })}
          {draft.start && draft.end && draft.start > draft.end ? (
            <p role="alert">Choose an end date on or after the start.</p>
          ) : (
            <Button className="primary">
              <Check />
              Apply filters
            </Button>
          )}
        </form>
      </dialog>
    </div>
  );
}
