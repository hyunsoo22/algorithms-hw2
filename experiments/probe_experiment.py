"""Measure separate-chaining lookup costs and compare them with theory."""

import csv
import random
from pathlib import Path

from src.hash_table import HashTable

CAPACITY = 4093
LOAD_FACTORS = (0.25, 0.5, 1, 2, 4)
RANDOM_SEED = 20261129
RESULTS_DIRECTORY = Path(__file__).resolve().parent
CSV_PATH = RESULTS_DIRECTORY / "results.csv"
SVG_PATH = RESULTS_DIRECTORY / "results.svg"


def _url(identifier: int) -> str:
    return f"https://example.com/{identifier:016x}"


def _measure(load_factor: float, seed: int) -> dict[str, float | int]:
    item_count = round(CAPACITY * load_factor)
    rng = random.Random(seed)
    identifiers = []
    seen = set()
    while len(identifiers) < item_count * 2:
        identifier = rng.getrandbits(64)
        if identifier not in seen:
            seen.add(identifier)
            identifiers.append(identifier)

    insertion_order = identifiers[:item_count]
    rng.shuffle(insertion_order)

    table: HashTable[int] = HashTable(capacity=CAPACITY, max_load=None)
    for identifier in insertion_order:
        table.put(_url(identifier), identifier)

    successful_queries = identifiers[:item_count]
    rng.shuffle(successful_queries)
    unsuccessful_queries = identifiers[item_count:]
    rng.shuffle(unsuccessful_queries)

    successful_average = sum(
        table.probe_count(_url(identifier))
        for identifier in successful_queries
    ) / item_count
    unsuccessful_average = sum(
        table.probe_count(_url(identifier))
        for identifier in unsuccessful_queries
    ) / item_count
    actual_load = item_count / CAPACITY

    return {
        "target_load_factor": load_factor,
        "actual_load_factor": actual_load,
        "item_count": item_count,
        "query_count": item_count,
        "successful_measured": successful_average,
        "successful_theoretical": 1 + actual_load / 2,
        "unsuccessful_measured": unsuccessful_average,
        "unsuccessful_theoretical": actual_load,
    }


def _write_csv(rows: list[dict[str, float | int]]) -> None:
    fieldnames = (
        "target_load_factor",
        "actual_load_factor",
        "item_count",
        "query_count",
        "successful_measured",
        "successful_theoretical",
        "unsuccessful_measured",
        "unsuccessful_theoretical",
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


def _svg_chart(
    *,
    x: int,
    title: str,
    rows: list[dict[str, float | int]],
    measured_key: str,
    theoretical_key: str,
) -> list[str]:
    plot_x = x + 48
    plot_y = 82
    plot_width = 330
    plot_height = 290
    max_load = 4.5
    max_probes = 5
    elements = [
        f'<text x="{x + 210}" y="55" class="chart-title">{title}</text>',
        f'<line x1="{plot_x}" y1="{plot_y}" '
        f'x2="{plot_x}" y2="{plot_y + plot_height}" class="axis"/>',
        f'<line x1="{plot_x}" y1="{plot_y + plot_height}" '
        f'x2="{plot_x + plot_width}" y2="{plot_y + plot_height}" '
        'class="axis"/>',
    ]

    for tick in range(max_probes + 1):
        tick_y = plot_y + plot_height - tick * plot_height / max_probes
        elements.append(
            f'<line x1="{plot_x - 4}" y1="{tick_y:.1f}" '
            f'x2="{plot_x + plot_width}" y2="{tick_y:.1f}" class="grid"/>'
        )
        elements.append(
            f'<text x="{plot_x - 12}" y="{tick_y + 4:.1f}" '
            f'class="tick" text-anchor="end">{tick}</text>'
        )

    for tick in range(5):
        tick_x = plot_x + tick * plot_width / max_load
        elements.append(
            f'<line x1="{tick_x:.1f}" y1="{plot_y + plot_height}" '
            f'x2="{tick_x:.1f}" y2="{plot_y + plot_height + 4}" '
            'class="axis"/>'
        )
        elements.append(
            f'<text x="{tick_x:.1f}" y="{plot_y + plot_height + 20}" '
            f'class="tick" text-anchor="middle">{tick}</text>'
        )

    for key, color in (
        (theoretical_key, "#d97706"),
        (measured_key, "#2563eb"),
    ):
        points = []
        for row in rows:
            load = float(row["actual_load_factor"])
            probes = float(row[key])
            point_x = plot_x + load * plot_width / max_load
            point_y = plot_y + plot_height - probes * plot_height / max_probes
            points.append((point_x, point_y))
        point_string = " ".join(
            f"{point_x:.1f},{point_y:.1f}" for point_x, point_y in points
        )
        elements.append(
            f'<polyline points="{point_string}" fill="none" '
            f'stroke="{color}" stroke-width="2.5"/>'
        )
        elements.extend(
            f'<circle cx="{point_x:.1f}" cy="{point_y:.1f}" r="4" '
            f'fill="{color}"/>'
            for point_x, point_y in points
        )

    elements.extend(
        (
            f'<text x="{plot_x + plot_width / 2:.1f}" '
            f'y="{plot_y + plot_height + 43}" class="axis-label" '
            'text-anchor="middle">Load factor (alpha)</text>',
            f'<text x="{x + 12}" y="{plot_y + plot_height / 2}" '
            'class="axis-label" text-anchor="middle" '
            f'transform="rotate(-90 {x + 12} '
            f'{plot_y + plot_height / 2})">Average node comparisons</text>',
        )
    )
    return elements


def _write_svg(rows: list[dict[str, float | int]]) -> None:
    elements = [
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'width="920" height="490" viewBox="0 0 920 490">',
        "<title>Separate-chaining lookup probe experiment</title>",
        "<style>"
        "text{font-family:Arial,sans-serif;fill:#1f2937}"
        ".chart-title{font-size:17px;font-weight:bold;text-anchor:middle}"
        ".tick{font-size:12px}.axis-label{font-size:13px}"
        ".axis{stroke:#374151;stroke-width:1}"
        ".grid{stroke:#d1d5db;stroke-width:1}"
        "</style>",
        '<text x="460" y="27" text-anchor="middle" '
        'font-size="20" font-weight="bold">'
        "Hash-table lookup probes (4093 buckets)</text>",
    ]
    elements.extend(
        _svg_chart(
            x=35,
            title="Successful searches",
            rows=rows,
            measured_key="successful_measured",
            theoretical_key="successful_theoretical",
        )
    )
    elements.extend(
        _svg_chart(
            x=485,
            title="Unsuccessful searches",
            rows=rows,
            measured_key="unsuccessful_measured",
            theoretical_key="unsuccessful_theoretical",
        )
    )
    elements.extend(
        (
            '<line x1="337" y1="455" x2="367" y2="455" '
            'stroke="#2563eb" stroke-width="2.5"/>',
            '<text x="373" y="459" font-size="12">Measured</text>',
            '<line x1="485" y1="455" x2="515" y2="455" '
            'stroke="#d97706" stroke-width="2.5"/>',
            '<text x="521" y="459" font-size="12">Theory</text>',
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
        "target_alpha,actual_alpha,n,success_measured,success_theory,"
        "failure_measured,failure_theory"
    )
    for row in rows:
        print(
            f"{row['target_load_factor']:.2f},"
            f"{row['actual_load_factor']:.6f},"
            f"{row['item_count']},"
            f"{row['successful_measured']:.6f},"
            f"{row['successful_theoretical']:.6f},"
            f"{row['unsuccessful_measured']:.6f},"
            f"{row['unsuccessful_theoretical']:.6f}"
        )
    print(f"Saved {CSV_PATH} and {SVG_PATH}")


if __name__ == "__main__":
    main()
