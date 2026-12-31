import { useState, useRef } from "react";
import { api, careerFilters, Filters, Page, date } from "@/lib/data";
import { Button } from "./ui/button";
import {
  Sparkles,
  ArrowUp,
  FileUp,
  ExternalLink,
  ShieldCheck,
} from "lucide-react";
type Hit = {
  key: string;
  citation: string;
  occupation: string;
  posted: string;
  state: string;
  score: number;
  cosine: number;
  weighted_skill_coverage: number;
  matched: string[];
  required_gaps: string[];
  preferred_gaps: string[];
  experience: string[];
};
type Answer = {
  answer: string;
  context?: {
    source: string;
    n: number;
    dates: string[];
    limitations: string;
    filters: Record<string, string>;
  };
  citation?: string;
  evidence?: Hit[];
  matches?: Hit[];
  skills?: string[];
  duration_mentions?: string[];
  learning_evidence?: Record<string, string[]>;
  limitations?: string;
};
function Evidence({ a }: { a: Answer }) {
  const meta = a.context;
  return (
    <div className="reply">
      <p>{a.answer}</p>
      {a.evidence?.map((h) => (
        <a
          key={h.key}
          className="citation"
          href={h.citation}
          target="_blank"
          rel="noreferrer"
        >
          {h.key} · {h.state} <ExternalLink />
        </a>
      ))}
      {a.citation?.startsWith("/api/") ? (
        <a href="/api/v1/statistics/salary" target="_blank" rel="noreferrer">
          View statistical release
        </a>
      ) : (
        a.citation && (
          <small>Snapshot {a.citation.split("/").pop()?.slice(0, 12)}</small>
        )
      )}
      {meta && (
        <details open>
          <summary>
            {meta.source} · n = {meta.n} · {meta.dates.join(" – ")}
          </summary>
          <p>
            {Object.entries(meta.filters)
              .map(([k, v]) => k + " = " + v)
              .join(" · ") || "All records in scope"}
          </p>
          <p>{meta.limitations}</p>
        </details>
      )}
    </div>
  );
}
function Resume({ filters }: { filters: Filters }) {
  const [text, setText] = useState(""),
    [file, select] = useState<File>(),
    [answer, show] = useState<Answer>(),
    [busy, setBusy] = useState(false),
    [error, fail] = useState("");
  const upload = useRef<HTMLInputElement>(null);
  async function run() {
    setBusy(true);
    fail("");
    show(undefined);
    try {
      const f = careerFilters(filters);
      if (file) {
        const kind = file.name.split(".").pop()?.toLowerCase();
        if (!kind || !["pdf", "docx"].includes(kind) || file.size > 2000000)
          throw new Error("Choose a PDF or DOCX up to 2 MB.");
        const qs = new URLSearchParams();
        Object.entries(f).forEach(([k, v]) => {
          if (v) qs.set(k, v);
        });
        show(await api<Answer>("career/upload/" + kind + "?" + qs, file));
      } else show(await api<Answer>("career/match", { text, filters: f }));
    } catch (e) {
      fail((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <div className="two">
        <section className="card">
          <h2>Your resume</h2>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              run();
            }}
          >
            <fieldset disabled={busy}>
              <label className="drop">
                <FileUp />
                {file?.name || "Choose a resume"}
                <small>PDF or DOCX · 2 MB maximum</small>
                <input
                  ref={upload}
                  aria-label="Upload resume"
                  type="file"
                  accept=".pdf,.docx"
                  onChange={(e) => {
                    select(e.target.files?.[0]);
                    setText("");
                    show(undefined);
                    fail("");
                  }}
                />
              </label>
              <label>
                Or paste resume text
                <textarea
                  rows={5}
                  value={text}
                  maxLength={30000}
                  onChange={(e) => {
                    setText(e.target.value);
                    select(undefined);
                    if (upload.current) upload.current.value = "";
                    show(undefined);
                    fail("");
                  }}
                  placeholder="Paste technical skills and experience…"
                />
              </label>
              <Button className="primary" disabled={!file && !text.trim()}>
                {busy ? "Comparing…" : "Find matching jobs"}
              </Button>
            </fieldset>
          </form>
          <p className="caption">
            <ShieldCheck /> Processed in memory. Your resume is not saved.
          </p>
          {error && <p role="alert">{error}</p>}
        </section>
        <section className="card">
          <h2>Learning priorities</h2>
          {answer ? (
            <>
              <Evidence a={answer} />
              <p>Skills found · {answer.skills?.join(", ") || "None"}</p>
              <p>
                Duration mentions ·{" "}
                {answer.duration_mentions?.join(", ") || "None"}
              </p>
              {Object.entries(answer.learning_evidence || {}).map(
                ([s, ids]) => (
                  <div className="line" key={s}>
                    {s}
                    <small>{ids.join(", ")}</small>
                  </div>
                ),
              )}
              <p className="caption">{answer.limitations}</p>
            </>
          ) : (
            <p className="caption">
              Check your skills against historical job descriptions. Required
              gaps take priority over preferred skills. Scores measure overlap
              and semantic similarity, never hiring probability.
            </p>
          )}
        </section>
      </div>
      {answer?.matches?.map((h, i) => (
        <section key={h.key} className="card">
          <div className="between wrap">
            <h2>
              {i + 1}. {h.occupation} · {h.state}
            </h2>
            <a href={h.citation} target="_blank" rel="noreferrer">
              {h.key} <ExternalLink />
            </a>
          </div>
          <p className="caption">
            {date(h.posted)} · Rank score {h.score.toFixed(3)} · 65% weighted
            skill coverage ({h.weighted_skill_coverage.toFixed(2)}) + 35% cosine
            similarity ({h.cosine.toFixed(2)})
          </p>
          <p>Matched · {h.matched.join(", ")}</p>
          <p>Required gaps · {h.required_gaps.join(", ") || "None detected"}</p>
          <p>
            Preferred gaps · {h.preferred_gaps.join(", ") || "None detected"}
          </p>
          <p>
            Duration mentions · {h.experience.join(", ") || "None detected"}
          </p>
        </section>
      ))}
    </>
  );
}
export function Tools({ page, filters }: { page: Page; filters: Filters }) {
  const [messages, set] = useState<{ question: string; a: Answer }[]>([]),
    [value, edit] = useState(""),
    [busy, wait] = useState(false),
    [error, fail] = useState("");
  async function ask(question: string) {
    if (!question.trim() || busy) return;
    wait(true);
    fail("");
    try {
      const a = await api<Answer>("career/ask", {
        question,
        filters: careerFilters(filters),
      });
      set((m) => [...m, { question, a }]);
      edit("");
    } catch (e) {
      fail((e as Error).message);
      edit(question);
    } finally {
      wait(false);
    }
  }
  if (page === "resume") return <Resume filters={filters} />;
  return (
    <section className="card chat">
      <div className="between">
        <h2>
          <Sparkles /> Career Copilot
        </h2>
        {!!messages.length && (
          <button disabled={busy} onClick={() => set([])}>
            Clear chat
          </button>
        )}
      </div>
      <p className="caption">
        Questions are evaluated independently against the current research
        selection. Use Resume Intelligence for personal matching.
      </p>
      <div className="chips">
        {[
          "Top skills",
          "Compare occupations",
          "Median salary",
          "Demand for Python",
          "Requirements for SQL",
          "Adjusted salary association for Python",
        ].map((v) => (
          <button key={v} disabled={busy} onClick={() => ask(v)}>
            {v}
          </button>
        ))}
      </div>
      <div aria-live="polite">
        {messages.map((m, i) => (
          <div key={i}>
            <p className="bubble">{m.question}</p>
            <Evidence a={m.a} />
          </div>
        ))}
        {busy && <p>Checking the evidence…</p>}
      </div>
      {error && <p role="alert">{error}</p>}
      <form
        className="composer"
        onSubmit={(e) => {
          e.preventDefault();
          ask(value);
        }}
      >
        <input
          aria-label="Question"
          placeholder="How many postings mention SQL?"
          maxLength={400}
          disabled={busy}
          value={value}
          onChange={(e) => edit(e.target.value)}
        />
        <Button
          className="primary"
          aria-label="Send question"
          disabled={busy || !value.trim()}
        >
          <ArrowUp />
        </Button>
      </form>
    </section>
  );
}
