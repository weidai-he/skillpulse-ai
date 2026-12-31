"""Render offline publication assets from the reviewed SkillPulse releases."""

import argparse
import base64
import html
import json
import re
from pathlib import Path
from statistics import mean
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs"
OUT = DOC / "publication"
FIG = OUT / "figures"
PAPER = "#F5F2EA"
INK = "#191919"
OLIVE = "#57624D"
RUST = "#9E482E"
GRID = "#DDD8CF"
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 12,
        "text.color": INK,
        "axes.labelcolor": INK,
        "xtick.color": INK,
        "ytick.color": INK,
        "svg.hashsalt": "skillpulse-publication",
        "svg.fonttype": "path",
    }
)
type Rows = list[tuple[str, list[float]]]


def get(name: str) -> dict[str, Any]:
    result: dict[str, Any] = json.loads((DOC / name).read_text(encoding="utf8"))
    return result


def check(condition: bool, detail: str) -> None:
    if not condition:
        raise ValueError(detail)


def plot(
    num: int,
    title: str,
    source: str,
    note: str,
    axis: str,
    rows: Rows,
    *,
    style: str = "bar",
    limit: float | None = None,
) -> str:
    height = 3.5 + len(rows) * (0.67 if style == "pair" else 0.49)
    fig = plt.figure(figsize=(11, height), facecolor=PAPER)
    ax = fig.add_axes(
        (0.305, 1.49 / height, 0.618, (height - 2.94) / height), facecolor=PAPER
    )

    def line(
        y: float,
        text: str,
        size: float,
        color: str = INK,
        bold: bool = False,
        serif: bool = False,
    ) -> None:
        fig.text(
            0.038,
            y / height,
            text,
            fontsize=size,
            color=color,
            weight="bold" if bold else "normal",
            family="DejaVu Serif" if serif else "DejaVu Sans",
            va="center",
        )

    line(
        height - 0.31,
        f"FIGURE  {num:02}     /     SKILLPULSE     •     FIELD NOTES",
        10,
        RUST,
        True,
    )
    line(height - 0.77, title, 19, serif=True)
    if style == "pair":
        line(height - 1.18, "●  Federal", 11, OLIVE, True)
        fig.text(
            0.18,
            (height - 1.18) / height,
            "◆  Private",
            color=RUST,
            weight="bold",
            va="center",
            size=11,
        )
    line(0.53, source, 10, OLIVE, True)
    line(0.24, note, 10)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows], size=11)
    ax.set_ylim(len(rows) - 0.45, -0.55)
    ax.set_xlabel(axis, size=11, labelpad=9)
    ax.tick_params(length=0, pad=7)
    ax.tick_params(axis="x", labelsize=10)
    ax.spines[:].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis="x", color=GRID, linewidth=0.9)
    xmax = limit or max(max(x) for _, x in rows) * 1.18
    ax.set_xlim(-20 if style == "forest" else 0, xmax)
    if style == "forest":
        ax.axvline(0, color=INK, linewidth=1)
    for i, (_, v) in enumerate(rows):
        if style == "pair":
            for j, x in enumerate(v):
                y = i + (-0.16 if j == 0 else 0.16)
                col = (OLIVE, RUST)[j]
                ax.hlines(y, 0, x, color=col, linewidth=1.4)
                ax.plot(x, y, marker=("o", "D")[j], color=col, ms=6, clip_on=False)
                ax.annotate(
                    f"{x:.1f}%",
                    (x, y),
                    xytext=(8, 0),
                    textcoords="offset points",
                    size=10,
                    va="center",
                    color=col,
                    weight="bold",
                )
        elif style == "forest":
            x, lo, hi = v
            ax.errorbar(
                x,
                i,
                xerr=[[x - lo], [hi - x]],
                fmt="o",
                color=RUST,
                capsize=4,
                lw=2,
                ms=7,
            )
            ax.annotate(
                f"{x:+.2f}%",
                (24, i),
                xytext=(6, 0),
                textcoords="offset points",
                va="center",
                bbox={"facecolor": PAPER, "edgecolor": "none", "pad": 1},
                size=10,
            )
        else:
            x = v[0]
            highlight = i == 0 if style == "mae" else i == len(rows) - 1 and num != 5
            color = RUST if highlight else OLIVE
            if style in ("mae", "score"):
                ax.hlines(i, 0, x, color=color, linewidth=2)
                ax.plot(x, i, "o", color=color, ms=9)
            else:
                ax.barh(i, x, height=0.48, color=color)
            label = f"{x:.3f}" if style == "score" else f"{x:,.0f}"
            ax.annotate(
                label,
                (x, i),
                xytext=(9, 0),
                textcoords="offset points",
                va="center",
                size=11,
                weight="bold",
            )
    fig.canvas.draw()
    for artist in [*fig.texts, *ax.get_yticklabels(), *ax.texts, ax.xaxis.label]:
        box = artist.get_window_extent()
        check(
            box.x0 >= 0
            and box.x1 <= fig.bbox.width
            and box.y0 >= 0
            and box.y1 <= fig.bbox.height,
            f"Figure {num} text clipped: {artist.get_text()}",
        )
    path = FIG / f"figure-{num:02}"
    fig.savefig(
        path.with_suffix(".svg"),
        metadata={"Date": None, "Title": title, "Description": source + " " + note},
    )
    fig.savefig(path.with_suffix(".png"), dpi=300)
    plt.close(fig)
    table = []
    for label, values in rows:
        value = " / ".join(
            f"{v:,.{3 if style == 'score' else 2 if style == 'forest' else 1 if style == 'pair' else 0}f}"
            for v in values
        )
        table.append(
            f"<tr><th scope='row'>{html.escape(label)}</th><td>{value}</td></tr>"
        )
    unit = {
        "pair": "Federal / private (%)",
        "forest": "Estimate / lower / upper (%)",
    }.get(style, axis)
    return f"<details><summary>Figure {num} data and source</summary><p>{html.escape(source)}. {html.escape(note)}</p><table><caption>{html.escape(title)}</caption><thead><tr><th>Category</th><th>{html.escape(unit)}</th></tr></thead><tbody>{''.join(table)}</tbody></table></details>"


def figures() -> list[str]:
    FIG.mkdir(parents=True, exist_ok=True)
    a = get("research-audit.json")
    f, p, c = a["cohorts"]
    q = get(p["version"] + ".json")
    s = get("../src/skillpulse/statistics/results.json")
    m = get("phase6-evaluation.json")
    r = get("retrieval-postgres.json")
    ai = get("career-evaluation.json")
    check(
        f["hash"]
        == s["meta"]["snapshot"]
        == m["meta"]["snapshot"]
        == r["context"]["snapshot"]
        == ai["snapshot"],
        "Federal fingerprint mismatch",
    )
    check(
        f["n"] + p["n"] == c["n"] == 836
        and q["salary"] == a["salary"]
        and q["roles"] == p["role"],
        "Release changed",
    )
    check(
        all(
            abs(mean(t["ndcg"] for t in r["details"][k]) - v["ndcg"]) < 1e-8
            for k, v in r["summary"].items()
        ),
        "Retrieval mismatch",
    )
    fed = f["version"]
    private = p["version"]
    combined = f"USAJOBS + Stapply  ·  {c['version']}  ·  Federal n = {f['n']}  /  Private n = {p['n']}"

    def paired(field: str, keys: list[str]) -> Rows:
        return [(k, [100 * g[field].get(k, 0) / g["n"] for g in [f, p]]) for k in keys]

    labels = {
        "xgb": "XGBoost",
        "global": "Global median",
        "local": "Occupation and state",
        "ridge": "Ridge",
        "elastic": "Elastic Net",
        "linear": "Linear regression",
        "forest": "Random forest",
    }
    dep = s["salary"]
    forests: Rows = [
        (x["skill"], [x["association_pct"], *x["ci95_pct"]])
        for x in sorted(dep["estimates"], key=lambda x: x["association_pct"])
    ]
    salary = a["salary"]
    return [
        plot(
            1,
            "The sample mixes an archive and a snapshot",
            f"USAJOBS + Stapply  ·  {c['version']}  ·  n = {c['n']}",
            "The sources cover different time windows. Bar length measures collected ads only.",
            "Screened advertisements (count)",
            [("Federal archive", [f["n"]]), ("Private snapshot", [p["n"]])],
        ),
        plot(
            2,
            "Which private ads survived screening?",
            f"Stapply  ·  {private}  ·  n = {q['fetched']:,} candidates",
            "Denominator begins after employer and title preselection. Each step retains a subset.",
            "Private advertisements remaining (count)",
            [
                (label, [q[key]])
                for key, label in [
                    ("fetched", "Selected records"),
                    ("verified", "Geography verified"),
                    ("relevant", "In-scope occupation"),
                    ("unique", "After deduplication"),
                ]
            ],
        ),
        plot(
            3,
            "Occupation mix depends on the source",
            combined,
            "A zero means no retained advertisement for that role. Federal intake targets series 1560.",
            "Share of each source sample (%)",
            paired("role", list(c["role"])),
            style="pair",
            limit=115,
        ),
        plot(
            4,
            "California and D.C. anchor different samples",
            combined,
            "Selected jurisdictions only. Unknown denotes a missing state and stays in each denominator.",
            "Share of each source sample (%)",
            paired("state", ["CA", "DC", "MD", "VA", "NY", "TX", "WA", "Unknown"]),
            style="pair",
            limit=48,
        ),
        plot(
            5,
            "Where the private sample is concentrated",
            f"Stapply  ·  {private}  ·  n = {p['n']}",
            "Broad groups assigned by the researcher. The registry favors employers on two platforms.",
            "Screened private advertisements (count)",
            [(k, [v]) for k, v in p["industry"].items()],
        ),
        plot(
            6,
            "A pay range can still lack a usable definition",
            f"Stapply  ·  {private}  ·  n = {p['n']}",
            "Annualization accepts known periods. The final screen requires explicit annual base pay.",
            "Private advertisements (count)",
            [
                ("All screened ads", [p["n"]]),
                ("USD bounds", [salary["disclosure"]["n"]]),
                ("Annualizable", [salary["annual_range"]["n"]]),
                (
                    "Single usable range",
                    [p["coverage"]["Single usable annualized range"]],
                ),
                ("Annual base range", [salary["verified_base"]["n"]]),
            ],
        ),
        plot(
            7,
            "How skill mentions relate to advertised pay",
            f"USAJOBS  ·  {fed}  ·  n = {dep['n']} Data Scientist ads",
            "Pointwise 95% intervals, employer-clustered errors. No test cleared the 5% false discovery threshold.",
            "Adjusted difference in geometric salary midpoint (%)",
            forests,
            style="forest",
            limit=32,
        ),
        plot(
            8,
            "Test errors remain large across models",
            f"USAJOBS  ·  {fed}  ·  n = {m['counts'][-1]} held-out ads",
            "Lower is better. Targets are advertised range midpoints with uncertain pay basis.",
            "Mean absolute error (USD per year)",
            [
                (labels[k], [v["mae"]])
                for k, v in sorted(m["test"].items(), key=lambda t: t[1]["mae"])
            ],
            style="mae",
            limit=33000,
        ),
        plot(
            9,
            "Hybrid search ranked tagged ads higher",
            f"USAJOBS  ·  {fed}  ·  {f['n']} ads  /  {len(r['details']['hybrid'])} queries",
            "PostgreSQL via PGlite. Automatic skill tags define relevance. Human review is pending.",
            "Mean NDCG at rank 5 (0 to 1, higher is better)",
            [
                (name, [r["summary"][key]["ndcg"]])
                for key, name in [
                    ("lexical", "Full text"),
                    ("vector", "Vector similarity"),
                    ("hybrid", "Rank fusion"),
                ]
            ],
            style="score",
            limit=1,
        ),
    ]


def build(tables: list[str]) -> int:
    source = (OUT / "article.md").read_text(encoding="utf8")
    head, body = source.split("## Abstract\n\n")
    title, subtitle, author = [s.strip("# *\n") for s in head.strip().split("\n\n")]
    abstract = body.split("\n\n")[0]
    sections = ("Abstract\n\n" + body).strip().split("\n## ")
    check(len(sections) == 15, "Expected 15 sections")

    def remove_notes(s: str) -> str:
        return re.sub(r" ?\[E\d+\]\([^)]+\)", "", s)

    prose = remove_notes("\n".join(s.partition("\n")[2] for s in sections[:-1]))
    prose = re.sub(r"!\[.*?\]\(.*?\)", "", prose)
    count = len(re.findall(r"\b\w+(?:[’'-]\w+|[.,]\d+)*", prose))
    check(3000 <= count <= 4500, "Article length outside editorial target")
    (OUT / "abstract.md").write_text(
        head + "## Abstract\n\n" + remove_notes(abstract) + "\n", encoding="utf8"
    )
    medium = remove_notes(
        source.split("## References and research transparency")[0]
    ).replace(".svg)", ".png)")
    medium = medium.replace("## Abstract", "## In brief").replace(
        "## The job that mentions statistics",
        "---\n\n## The job that mentions statistics",
    )
    medium += "## A note on the evidence\n\nI used [USAJOBS historical announcements](https://developer.usajobs.gov/api-reference/get-api-historicjoa) and [Stapply snapshots](https://data.stapply.ai/). The statistical, prediction and retrieval experiments use federal-1560-2024-25 only. The private-v1-2026-12-30 release adds factual metadata. I excluded private descriptions and synthetic demonstrations. The accompanying [evidence register](evidence-register.md) and [references](references.md) document the calculations and access limits.\n"
    (OUT / "medium-version.md").write_text(medium, encoding="utf8")
    md = MarkdownIt("commonmark", {"html": False})

    def chart(match: re.Match[str]) -> str:
        caption, key = match.groups()
        img = (FIG / f"figure-{key}.svg").read_bytes()
        uri = base64.b64encode(img).decode()
        return f'<figure id="fig-{key}"><img alt="{caption}" src="data:image/svg+xml;base64,{uri}"><figcaption>{caption}</figcaption>{tables[int(key) - 1]}</figure>'

    def render(s: str) -> str:
        out = md.render(s)
        out = re.sub(
            r'<p><img src="figures/figure-(\d+).svg" alt="([^"]+)" /></p>',
            r"<plot>\2|\1</plot>",
            out,
        )
        out = re.sub(r"<plot>(.*?)\|(\d+)</plot>", chart, out)
        out = re.sub(
            r'href="evidence-register.md#(e\d+)"', r'class="cite" href="#\1"', out
        )
        return out.replace('href="evidence-register.md"', 'href="#register"').replace(
            'href="references.md"', 'href="#sources"'
        )

    toc = []
    parts = []
    for i, section in enumerate(sections, 1):
        label, _, content = section.partition("\n")
        toc.append(f'<li><a href="#s{i}">{html.escape(label)}</a></li>')
        parts.append(
            f'<section id="s{i}"><h2><span>{i:02}</span>{html.escape(label)}</h2>{render(content)}</section>'
        )
    for doc, key in [("evidence-register", "register"), ("references", "sources")]:
        notes = render((OUT / f"{doc}.md").read_text(encoding="utf8"))
        notes = notes.replace("h2>", "h3>").replace("h1>", "h2>")
        notes = re.sub(r"<h3>E(\d+)</h3>", r'<h3 id="e\1">E\1</h3>', notes)
        notes = re.sub(
            r'<a href="(\.\./[^"]+)">([^<]+)</a>', r"\2 <code>\1</code>", notes
        )
        parts.append(f'<aside id="{key}">{notes}</aside>')
    css = (OUT / "style.css").read_text(encoding="utf8")
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="author" content="{author}"><meta name="description" content="{html.escape(subtitle)}"><title>{title} — {author}</title><style>{css}</style></head>
<body id="top"><a class="skip" href="#s1">Skip to abstract</a>
<header><div class="mast"><strong>SkillPulse</strong><span>Field notes &nbsp; / &nbsp; Labor markets</span></div>
<h1>{title}</h1><p>{subtitle}</p><div class="by">By {author} &nbsp; · &nbsp; Research article &nbsp; · &nbsp; {count:,} words</div></header>
<nav aria-label="Article"><details><summary>Contents</summary><ol>{"".join(toc)}</ol></details><a href="#register">Evidence</a><a href="#sources">References</a></nav>
<main><article>{"".join(parts)}</article></main>
<footer><a href="#top">Back to title ↑</a><span>SkillPulse &nbsp; / &nbsp; David</span></footer></body></html>"""
    check(page.count("<figure ") == len(tables) == 9, "Missing figure")
    check(
        set(re.findall('href="#([^"]+)"', page))
        <= set(re.findall('id="([^"]+)"', page)),
        "Broken internal link",
    )
    (OUT / "article.html").write_text(page, encoding="utf8")
    return count


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    files = [OUT / f for f in ("article.html", "medium-version.md", "abstract.md")] + [
        FIG / f"figure-{i:02}.{ext}" for i in range(1, 10) for ext in ("png", "svg")
    ]
    previous = {f: f.read_bytes() for f in files} if args.check else {}
    try:
        count = build(figures())
        changed = [f.name for f, old in previous.items() if f.read_bytes() != old]
        check(not changed, f"Publication drift: {changed}")
    finally:
        for path, old in previous.items():
            if not path.exists() or path.read_bytes() != old:
                path.write_bytes(old)
    print(f"{count} narrative words, 15 sections, 9 figures in SVG and 300 dpi PNG")


if __name__ == "__main__":
    main()
