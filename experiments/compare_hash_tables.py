"""Compare separate chaining and linear probing at matching load factors."""

import csv
import math
import random
from pathlib import Path

from src.hash_table import HashTable
from src.linear_probing_hash_table import LinearProbingHashTable

CAPACITY = 4093
LOAD_FACTORS = tuple(step / 10 for step in range(1, 10))
RANDOM_SEED = 20261129
RESULTS_DIRECTORY = Path(__file__).resolve().parent
CSV_PATH = RESULTS_DIRECTORY / "comparison.csv"
SVG_PATH = RESULTS_DIRECTORY / "comparison.svg"


def _url(identifier: int) -> str:
    return f"https://example.com/{identifier:016x}"


def _unique_identifiers(rng: random.Random, count: int) -> list[int]:
    identifiers = []
    seen = set()
    while len(identifiers) < count:
        identifier = rng.getrandbits(64)
        if identifier not in seen:
            seen.add(identifier)
            identifiers.append(identifier)
    return identifiers


def _average_probes(
    table: HashTable[int], identifiers: list[int]
) -> float:
    total = sum(table.probe_count(_url(identifier)) for identifier in identifiers)
    return total / len(identifiers)


def _measure(load_factor: float, seed: int) -> dict[str, float | int]:
    item_count = round(CAPACITY * load_factor)
    rng = random.Random(seed)
    identifiers = _unique_identifiers(rng, item_count * 2)
    stored_identifiers = identifiers[:item_count]
    missing_identifiers = identifiers[item_count:]

    insertion_order = stored_identifiers.copy()
    rng.shuffle(insertion_order)
    successful_queries = stored_identifiers.copy()
    rng.shuffle(successful_queries)
    unsuccessful_queries = missing_identifiers.copy()
    rng.shuffle(unsuccessful_queries)

    chaining: HashTable[int] = HashTable(capacity=CAPACITY, max_load=None)
    linear: LinearProbingHashTable[int] = LinearProbingHashTable(
        capacity=CAPACITY, max_load=None
    )
    for identifier in insertion_order:
        url = _url(identifier)
        chaining.put(url, identifier)
        linear.put(url, identifier)

    actual_load = item_count / CAPACITY
    return {
        "target_load_factor": load_factor,
        "actual_load_factor": actual_load,
        "item_count": item_count,
        "query_count": item_count,
        "chaining_success_measured": _average_probes(
            chaining, successful_queries
        ),
        "chaining_success_theoretical": 1 + actual_load / 2,
        "chaining_failure_measured": _average_probes(
            chaining, unsuccessful_queries
        ),
        "chaining_failure_theoretical": actual_load,
        "linear_success_measured": _average_probes(linear, successful_queries),
        "linear_success_theoretical": (
            1 + 1 / (1 - actual_load)
        )
        / 2,
        "linear_failure_measured": _average_probes(
            linear, unsuccessful_queries
        ),
        "linear_failure_theoretical": (
            1 + 1 / (1 - actual_load) ** 2
        )
        / 2,
    }


def _write_csv(rows: list[dict[str, float | int]]) -> None:
    fieldnames = (
        "target_load_factor",
        "actual_load_factor",
        "item_count",
        "query_count",
        "chaining_success_measured",
        "chaining_success_theoretical",
        "chaining_failure_measured",
        "chaining_failure_theoretical",
        "linear_success_measured",
        "linear_success_theoretical",
        "linear_failure_measured",
        "linear_failure_theoretical",
    )
    with CSV_PATH.open("w", newline="", encoding="utf-8") as result_file:
        writer = csv.DictWriter(result_file, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    key: (
                        f"{value:.6f}"
                        if isinstance(value, float)
                        else value
                    )
                    for key, value in row.items()
                }
            )


def _write_svg(rows: list[dict[str, float | int]]) -> None:
    width = 1200
    height = 630
    plot_left = 100
    plot_top = 75
    plot_width = 1030
    plot_height = 405
    max_probes = 55
    log_max = math.log1p(max_probes)
    elements = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
        f'height="{height}" viewBox="0 0 {width} {height}">',
        "<title>Chaining and linear probing comparison</title>",
        "<style>"
        "text{font-family:Arial,sans-serif;fill:#1f2937}"
        ".title{font-size:20px;font-weight:bold}"
        ".tick{font-size:12px}.axis-label{font-size:14px}"
        ".grid{stroke:#d1d5db;stroke-width:1}"
        ".axis{stroke:#374151;stroke-width:1}"
        "</style>",
        '<text x="600" y="30" text-anchor="middle" class="title">'
        "Separate chaining vs linear probing (4093 buckets)</text>",
        '<text x="600" y="52" text-anchor="middle" font-size="12">'
        "Solid: experiment; dashed: theory; y-axis uses log(1 + probes)"
        "</text>",
        f'<line x1="{plot_left}" y1="{plot_top}" '
        f'x2="{plot_left}" y2="{plot_top + plot_height}" class="axis"/>',
        f'<line x1="{plot_left}" y1="{plot_top + plot_height}" '
        f'x2="{plot_left + plot_width}" y2="{plot_top + plot_height}" '
        'class="axis"/>',
    ]

    for tick in (0, 1, 2, 5, 10, 20, 50):
        y = plot_top + plot_height - math.log1p(tick) / log_max * plot_height
        elements.append(
            f'<line x1="{plot_left - 4}" y1="{y:.1f}" '
            f'x2="{plot_left + plot_width}" y2="{y:.1f}" class="grid"/>'
        )
        elements.append(
            f'<text x="{plot_left - 12}" y="{y + 4:.1f}" '
            f'class="tick" text-anchor="end">{tick}</text>'
        )

    for tick in range(1, 10):
        load_factor = tick / 10
        x = plot_left + (load_factor - 0.1) / 0.8 * plot_width
        elements.append(
            f'<line x1="{x:.1f}" y1="{plot_top + plot_height}" '
            f'x2="{x:.1f}" y2="{plot_top + plot_height + 4}" class="axis"/>'
        )
        elements.append(
            f'<text x="{x:.1f}" y="{plot_top + plot_height + 20}" '
            f'class="tick" text-anchor="middle">{load_factor:.1f}</text>'
        )

    series = (
        ("Chaining success", "chaining_success", "#2563eb"),
        ("Chaining failure", "chaining_failure", "#0891b2"),
        ("Linear success", "linear_success", "#d97706"),
        ("Linear failure", "linear_failure", "#dc2626"),
    )
    for _, key, color in series:
        for suffix, dash in (
            ("theoretical", 'stroke-dasharray="7 5"'),
            ("measured", ""),
        ):
            points = []
            for row in rows:
                alpha = float(row["target_load_factor"])
                probes = float(row[f"{key}_{suffix}"])
                x = plot_left + (alpha - 0.1) / 0.8 * plot_width
                y = (
                    plot_top
                    + plot_height
                    - math.log1p(probes) / log_max * plot_height
                )
                points.append((x, y))
            point_list = " ".join(
                f"{x:.1f},{y:.1f}" for x, y in points
            )
            elements.append(
                f'<polyline points="{point_list}" fill="none" '
                f'stroke="{color}" stroke-width="2.5" {dash}/>'
            )
            elements.extend(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="{color}"/>'
                for x, y in points
            )

    elements.extend(
        (
            f'<text x="{plot_left + plot_width / 2}" '
            f'y="{plot_top + plot_height + 48}" class="axis-label" '
            'text-anchor="middle">Load factor (alpha)</text>',
            f'<text x="25" y="{plot_top + plot_height / 2}" '
            'class="axis-label" text-anchor="middle" '
            f'transform="rotate(-90 25 {plot_top + plot_height / 2})">'
            "Average probes (logarithmic scale)</text>",
        )
    )

    legend_y = 548
    for index, (label, _, color) in enumerate(series):
        x = 90 + index * 270
        elements.append(
            f'<line x1="{x}" y1="{legend_y}" x2="{x + 28}" y2="{legend_y}" '
            f'stroke="{color}" stroke-width="2.5"/>'
        )
        elements.append(
            f'<text x="{x + 36}" y="{legend_y + 4}" font-size="12">'
            f"{label}</text>"
        )
    elements.extend(
        (
            '<line x1="385" y1="585" x2="415" y2="585" '
            'stroke="#4b5563" stroke-width="2.5"/>',
            '<text x="422" y="589" font-size="12">Experiment</text>',
            '<line x1="545" y1="585" x2="575" y2="585" '
            'stroke="#4b5563" stroke-width="2.5" '
            'stroke-dasharray="7 5"/>',
            '<text x="582" y="589" font-size="12">Theory</text>',
            "</svg>",
        )
    )
    SVG_PATH.write_text("\n".join(elements), encoding="utf-8")


def main() -> None:
    rows = [
        _measure(load_factor, RANDOM_SEED + index)
        for index, load_factor in enumerate(LOAD_FACTORS)
    ]
    _write_csv(rows)
    _write_svg(rows)

    print(
        "alpha,chain_success,chain_failure,linear_success,linear_failure "
        "(each measured / theory)"
    )
    for row in rows:
        print(
            f"{row['target_load_factor']:.1f},"
            f"{row['chaining_success_measured']:.3f}/"
            f"{row['chaining_success_theoretical']:.3f},"
            f"{row['chaining_failure_measured']:.3f}/"
            f"{row['chaining_failure_theoretical']:.3f},"
            f"{row['linear_success_measured']:.3f}/"
            f"{row['linear_success_theoretical']:.3f},"
            f"{row['linear_failure_measured']:.3f}/"
            f"{row['linear_failure_theoretical']:.3f}"
        )
    print(f"Saved {CSV_PATH} and {SVG_PATH}")


if __name__ == "__main__":
    main()
