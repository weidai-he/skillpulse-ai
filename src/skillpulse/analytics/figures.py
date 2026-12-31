"""Count-based plots for the frozen research sample."""

from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np

from skillpulse.analytics.cohort import Row

INK = "#162b44"
TEAL = "#047d76"
BLUE = "#3869bd"
ORANGE = "#bc5b24"


def panels(title: str, subtitle: str) -> tuple[Any, Any, Any]:
    plt.rcParams.update(
        {
            "font.size": 10,
            "text.parse_math": False,
            "text.color": INK,
            "axes.labelcolor": INK,
            "xtick.color": INK,
            "ytick.color": INK,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "axes.spines.bottom": False,
        }
    )
    fig, (a, b) = plt.subplots(1, 2, figsize=(13, 5.6))
    fig.subplots_adjust(top=0.73, bottom=0.16, left=0.16, right=0.965, wspace=0.56)
    fig.text(0.035, 0.89, title, fontsize=18, fontweight="bold")
    fig.text(0.035, 0.825, subtitle, color="#506780", fontsize=11)
    return fig, a, b


def save(fig: Any, path: Path) -> None:
    fig.savefig(path, dpi=140, facecolor="white")
    plt.close(fig)


def bars(ax: Any, title: str, labels: list[str], values: list[int], color: str) -> None:
    ax.set_title(title, loc="left", fontweight="bold", pad=14)
    y = np.arange(len(labels))
    plot = ax.barh(y, values, color=color, height=0.56)
    ax.set_yticks(y, labels)
    ax.invert_yaxis()
    ax.set_xlim(0, max([1, *values]) * 1.19)
    ax.set_xticks([])
    ax.tick_params(length=0)
    ax.bar_label(plot, padding=6, fontweight="bold")


def quality(result: Row, path: Path) -> None:
    ov = result["overview"]
    n = ov["postings"]
    fig, a, b = panels(
        "Where the sample has information gaps",
        f"USAJOBS   /   Data Scientist   /   January 2024      •      {n} retained U.S. announcements      •      Counts, not national estimates",
    )
    miss = ov["missing"]
    bars(
        a,
        "Records missing each field",
        [
            "Work arrangement",
            "Metro area",
            "Structured years",
            "Title seniority",
            "Closed pay range",
            "Skill extraction",
        ],
        [
            miss[k]["count"]
            for k in (
                "arrangement",
                "metro",
                "structured_years",
                "seniority",
                "closed_salary",
                "extraction",
            )
        ],
        ORANGE,
    )
    bars(
        b,
        "Postings by jurisdiction",
        [v["label"] for v in ov["state"]],
        [v["count"] for v in ov["state"]],
        BLUE,
    )
    fig.text(
        0.035,
        0.055,
        "A completed extraction can still miss requirements. Missing work arrangements remain unclassified.",
        color="#506780",
    )
    save(fig, path)


def demand(result: Row, path: Path) -> None:
    salary = result["salary"]
    top = result["skills"][:8]
    fig, a, b = panels(
        "Skill mentions and advertised pay",
        f"USAJOBS   /   January 2024      •      {result['overview']['analyzed']} analyzed announcements      •      {salary['coverage']['count']} closed annual USD ranges",
    )
    labels = [
        "NLP" if x["skill"] == "Natural language processing" else x["skill"]
        for x in top
    ]
    bars(a, "Postings mentioning each term", labels, [x["count"] for x in top], TEAL)
    bars(
        b,
        "Postings by range midpoint",
        [
            f"${v['lower'] // 1000}k to <${v['upper_exclusive'] // 1000}k"
            for v in salary["bands"]
        ],
        [v["count"] for v in salary["bands"]],
        BLUE,
    )
    fig.text(
        0.035,
        0.055,
        "Statistics appears in degree language. Skill mentions can overlap. Range midpoints do not measure actual earnings.",
        color="#506780",
    )
    save(fig, path)


def network(data: Row, path: Path) -> None:
    fig, a, b = panels(
        "Which terms appear together?",
        f"USAJOBS   /   {data['analyzed']} announcements      •      Up to eight most frequent skills      •      Darker cells indicate greater overlap",
    )
    fig.subplots_adjust(left=0.17, bottom=0.29, wspace=0.30, right=0.98, top=0.71)
    labels = [
        {
            "Natural language processing": "NLP",
            "Machine learning": "ML",
            "Data visualization": "Visualization",
        }.get(s, s)
        for s in data["labels"][:8]
    ]
    n = len(labels)
    matrix = np.array(data["jaccard"])[:n, :n]
    a.imshow(matrix, cmap="GnBu", vmin=0, vmax=1)
    a.set_title("Jaccard similarity", fontweight="bold", pad=12)
    a.set_xticks(range(n), labels, rotation=42, ha="right", fontsize=9)
    a.set_yticks(range(n), labels, fontsize=9)
    a.tick_params(length=0)
    for i in range(n):
        for j in range(n):
            a.text(
                j,
                i,
                f"{matrix[i, j]:.2f}",
                ha="center",
                va="center",
                fontsize=8,
                color="white" if matrix[i, j] > 0.55 else INK,
            )
    g = nx.Graph()
    g.add_nodes_from(labels)
    for i in range(n):
        for j in range(i):
            if data["counts"][i][j] >= 3:
                g.add_edge(labels[i], labels[j], weight=data["counts"][i][j])
    pos = nx.circular_layout(g)
    b.set_title("Pairs in at least three postings", fontweight="bold", pad=12)
    nx.draw_networkx_edges(
        g,
        pos,
        ax=b,
        width=[g[u][v]["weight"] * 0.85 for u, v in g.edges],
        edge_color="#8bb5c7",
    )
    nx.draw_networkx_nodes(g, pos, ax=b, node_size=180, node_color=TEAL)
    nx.draw_networkx_labels(
        g,
        {k: v * (1.39 if k == "Statistics" else 1.27) for k, v in pos.items()},
        ax=b,
        font_size=9,
        font_color=INK,
        font_weight="bold",
    )
    b.set_xlim(-1.65, 1.82)
    b.set_ylim(-1.48, 1.48)
    b.axis("off")
    fig.text(
        0.035,
        0.035,
        "ML = machine learning. NLP = natural language processing. Thicker edges indicate more joint mentions.",
        color="#506780",
    )
    save(fig, path)


def projection(result: Row, path: Path) -> None:
    fig, a, b = panels(
        "Document similarity depends on representation",
        f"USAJOBS   /   {result['documents']} announcements      •      Two principal components      •      K-means with three groups, shown for inspection",
    )
    for ax, (name, p) in zip((a, b), result["projection"].items(), strict=True):
        labels = next(
            r["labels"]
            for r in result["scores"]
            if r["representation"] == name and r["method"] == "K-means" and r["k"] == 3
        )
        xy = np.array(p["coordinates"])
        ax.scatter(
            xy[:, 0],
            xy[:, 1],
            color=[[TEAL, BLUE, ORANGE][i] for i in labels],
            s=68,
            edgecolor="white",
            alpha=0.83,
        )
        ax.set_title(
            name + "   /   variance fraction " + format(sum(p["variance"]), ".2f"),
            fontweight="bold",
        )
        ax.set_xlabel("PC 1")
        ax.set_ylabel("PC 2")
        ax.set_axisbelow(True)
        ax.grid(color="#e4ebef")
    fig.text(
        0.035,
        0.045,
        "Colors index groups within each panel. Labels are arbitrary and do not represent occupations.",
        color="#506780",
    )
    save(fig, path)
