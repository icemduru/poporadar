"""Milestone 0: Live API Data Discovery Spike for PöpöRadar.

Inspects all 4 external data sources (Sotkanet, THL Sampo Weekly Clinical,
THL Wastewater Surveillance, and FMI Open Data WFS), prints schema/format
summaries, and saves compact sample fixtures to tests/fixtures/.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
from lxml import etree

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "tests" / "fixtures"
FIXTURES_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "PopoRadar/0.1 (https://github.com/poporadar)"}


def explore_sotkanet(client: httpx.Client) -> None:
    print("\n" + "=" * 72)
    print("1. THL SOTKANET REST API")
    print("=" * 72)

    regions_url = "https://sotkanet.fi/rest/1.1/regions"
    resp = client.get(regions_url)
    resp.raise_for_status()
    regions = resp.json()

    categories = Counter(r.get("category") for r in regions)
    print(f"Total regions: {len(regions)}")
    print(f"Categories: {dict(categories)}")

    hva = [r for r in regions if r.get("category") == "HYVINVOINTIALUE"]
    maa = [r for r in regions if r.get("category") == "MAA"]
    print(f"\nHYVINVOINTIALUE count: {len(hva)}")
    for r in sorted(hva, key=lambda x: str(x.get("code", "")))[:6]:
        print(
            f"  id={r['id']} code={r['code']} fi={r['title'].get('fi')} en={r['title'].get('en')}"
        )
    print("  ...")
    for r in maa:
        print(
            f"MAA: id={r['id']} code={r['code']} fi={r['title'].get('fi')} en={r['title'].get('en')}"
        )

    pop_url = "https://sotkanet.fi/rest/1.1/json"
    pop_params = {"indicator": 127, "years": [2023, 2024, 2025], "genders": "total"}
    pop_resp = client.get(pop_url, params=pop_params)
    pop_resp.raise_for_status()
    pop_rows = pop_resp.json()

    hva_ids = {r["id"] for r in hva} | {r["id"] for r in maa}
    hva_pop = [row for row in pop_rows if row.get("region") in hva_ids]
    pop_years = Counter(row.get("year") for row in hva_pop)
    print(
        f"\nIndicator 127 (Population) rows for HVA+MAA: {len(hva_pop)} | by year: {dict(sorted(pop_years.items()))}"
    )

    sample_fixture = {
        "source_url": regions_url,
        "categories": dict(categories),
        "maa": maa,
        "hyvinvointialueet": hva,
        "sample_population_rows": hva_pop[:15],
    }
    (FIXTURES_DIR / "sotkanet_regions_sample.json").write_text(
        json.dumps(sample_fixture, indent=2, ensure_ascii=False)
    )
    print("Saved fixture: tests/fixtures/sotkanet_regions_sample.json")


def _parse_jsonp(text: str) -> list | dict:
    match = re.match(r"^[^(]+\((.*)\)\s*;?\s*$", text, re.S)
    if not match:
        raise ValueError("Expected JSONP payload")
    return json.loads(match.group(1))


def explore_thl_sampo_weekly(client: httpx.Client) -> None:
    print("\n" + "=" * 72)
    print("2. THL SAMPO INFECTIOUS DISEASES REGISTER — WEEKLY CUBE (casesweek)")
    print("=" * 72)

    dims_url = "https://sampo.thl.fi/pivot/prod/en/ttr/casesweek/fact_ttr_casesweek.dimensions.json"
    dims_resp = client.get(dims_url)
    dims_resp.raise_for_status()
    dims = _parse_jsonp(dims_resp.text)

    print(f"Dimensions ({len(dims)}): {[d['id'] for d in dims]}")
    microbes = dims[0]["children"][0]["children"]
    print(f"Microbes ({len(microbes)}):")
    for m in microbes:
        print(f"  sid={m['sid']} code={m.get('code')} label={m['label']}")

    # Inspect latest weeks in yearweek dimension
    years = dims[1]["children"][0]["children"]
    latest_year = years[-1]
    latest_weeks = latest_year.get("children", [])
    print(f"\nLatest year: {latest_year['label']} ({len(latest_weeks)} weeks), tail 4:")
    for w in latest_weeks[-4:]:
        print(f"  sid={w['sid']} code={w.get('code')} label={w['label']}")

    # Inspect all HVA entries
    hvas = dims[2]["children"][0]["children"]
    print(f"\nHVA areas ({len(hvas)}), sample 5:")
    for h in hvas[:5]:
        print(f"  sid={h['sid']} code={h.get('code')} label={h['label']}")

    # Query a concrete slice: Influenza A (877942), latest 4 weeks by HVA (hva-841988L)
    week_sids = ".".join(str(w["sid"]) for w in latest_weeks[-4:])
    data_url = "https://sampo.thl.fi/pivot/prod/en/ttr/casesweek/fact_ttr_casesweek.json"
    params = {
        "row": "hva-841988L",
        "column": f"yearweek-{week_sids}",
        "filter": "nidrreportgroup-877942",
    }
    slice_resp = client.get(data_url, params=params)
    slice_resp.raise_for_status()
    slice_data = slice_resp.json()["dataset"]
    print(f"\nSlice query URL: {slice_resp.url}")
    print(f"Slice dims: {slice_data['dimension']['id']} sizes={slice_data['dimension']['size']}")
    vals = slice_data.get("value", {})
    print(f"Total cells returned: {len(vals)}, sample 12: {list(vals.items())[:12]}")

    # Check if SARS-CoV-2 is in casesweek or only monthly/covid19case
    has_covid = any("sars" in m["label"].lower() or "covid" in m["label"].lower() for m in microbes)
    print(f"SARS-CoV-2 in casesweek? {has_covid}")

    fixture = {
        "dimensions_url": dims_url,
        "slice_url": str(slice_resp.url),
        "microbes": [
            {"sid": m["sid"], "code": m.get("code"), "label": m["label"]} for m in microbes
        ],
        "latest_year": latest_year["label"],
        "latest_weeks": [
            {"sid": w["sid"], "code": w.get("code"), "label": w["label"]} for w in latest_weeks[-8:]
        ],
        "hvas": [{"sid": h["sid"], "code": h.get("code"), "label": h["label"]} for h in hvas],
        "sample_slice": slice_data,
    }
    (FIXTURES_DIR / "thl_ttr_cases_sample.json").write_text(
        json.dumps(fixture, indent=2, ensure_ascii=False)
    )
    print("Saved fixture: tests/fixtures/thl_ttr_cases_sample.json")


def explore_thl_wastewater(client: httpx.Client) -> None:
    print("\n" + "=" * 72)
    print("3. THL WASTEWATER SURVEILLANCE REPORT")
    print("=" * 72)

    url = "https://www.thl.fi/episeuranta/jatevesi/wastewater_weekly_report.html"
    resp = client.get(url, timeout=30)
    resp.raise_for_status()
    html = resp.text
    print(f"HTML size: {len(html):,} bytes")

    widgets = re.findall(
        r'<script type="application/json" data-for="([^"]+)">(.*?)</script>',
        html,
        flags=re.S,
    )
    print(f"Found {len(widgets)} htmlwidget JSON blocks:")

    tables = []
    plotly_summaries = []
    for wid, payload in widgets:
        obj = json.loads(payload)
        x = obj.get("x", {})
        if not isinstance(x, dict):
            continue
        if "container" in x and isinstance(x.get("data"), list):
            ths = re.findall(r"<th[^>]*>(.*?)</th>", x["container"], flags=re.S)
            cols = [re.sub(r"<[^>]+>", "", t).strip() for t in ths]
            data_cols = x["data"]
            row_cnt = len(data_cols[0]) if data_cols else 0
            sample_rows = [[col[i] for col in data_cols] for i in range(min(5, row_cnt))]
            print(f"\n  [DT Table] {wid}: cols={cols}, rows={row_cnt}")
            for sr in sample_rows[:3]:
                print(f"    {sr}")
            tables.append(
                {
                    "widget_id": wid,
                    "columns": cols,
                    "row_count": row_cnt,
                    "rows_sample": sample_rows,
                }
            )
        elif isinstance(x.get("data"), list) and x["data"] and isinstance(x["data"][0], dict):
            title = x.get("layout", {}).get("title", {})
            if isinstance(title, dict):
                title = title.get("text", "")
            yaxis = x.get("layout", {}).get("yaxis", {}).get("title", {})
            if isinstance(yaxis, dict):
                yaxis = yaxis.get("text", "")
            traces = x["data"]
            trace_info = [
                {
                    "name": t.get("name"),
                    "type": t.get("type"),
                    "points": len(t.get("x", [])),
                    "last_x": t.get("x", [])[-3:],
                    "last_y": t.get("y", [])[-3:],
                }
                for t in traces
            ]
            print(
                f"\n  [Plotly] {wid}: title={str(title)[:65]!r} | y={str(yaxis)[:40]!r} | traces={len(traces)}"
            )
            for ti in trace_info[:3]:
                print(
                    f"    trace={ti['name']!r} pts={ti['points']} last_x={ti['last_x']} last_y={ti['last_y']}"
                )
            plotly_summaries.append(
                {
                    "widget_id": wid,
                    "title": title,
                    "yaxis": yaxis,
                    "traces": trace_info,
                }
            )

    fixture = {
        "source_url": url,
        "tables": tables,
        "plotly_summaries": plotly_summaries,
    }
    (FIXTURES_DIR / "thl_wastewater_sample.json").write_text(
        json.dumps(fixture, indent=2, ensure_ascii=False)
    )
    print("\nSaved fixture: tests/fixtures/thl_wastewater_sample.json")


def explore_fmi_wfs(client: httpx.Client) -> None:
    print("\n" + "=" * 72)
    print("4. FMI OPEN DATA WFS API (Hourly Temp + Relative Humidity)")
    print("=" * 72)

    wfs_url = "https://opendata.fmi.fi/wfs"
    end_dt = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
    start_dt = end_dt - timedelta(days=3)

    r = client.get(
        wfs_url,
        params={
            "service": "WFS",
            "version": "2.0.0",
            "request": "getFeature",
            "storedquery_id": "fmi::observations::weather::hourly::simple",
            "place": "helsinki",
            "starttime": start_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "endtime": end_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "parameters": "TA_PT1H_AVG,RH_PT1H_AVG",
        },
    )
    r.raise_for_status()
    root = etree.fromstring(r.content)
    ns = "{http://xml.fmi.fi/schema/wfs/2.0}"
    elems = root.findall(f".//{ns}BsWfsElement")
    param_counts = Counter(el.findtext(f"{ns}ParameterName") for el in elems)
    print(f"Query URL: {r.url}")
    print(
        f"HTTP {r.status_code} | {len(r.content):,} bytes | BsWfsElements={len(elems)} | params={dict(param_counts)}"
    )
    for el in elems[:6]:
        print(
            f"  {el.findtext(f'{ns}Time')} | "
            f"{el.findtext(f'{ns}ParameterName')} = {el.findtext(f'{ns}ParameterValue')}"
        )

    (FIXTURES_DIR / "fmi_weather_sample.xml").write_bytes(r.content)
    print("Saved fixture: tests/fixtures/fmi_weather_sample.xml")


def main() -> None:
    with httpx.Client(headers=HEADERS, timeout=25.0, follow_redirects=True) as client:
        explore_sotkanet(client)
        explore_thl_sampo_weekly(client)
        explore_thl_wastewater(client)
        explore_fmi_wfs(client)
    print("\nDone! All 4 sources explored successfully.")


if __name__ == "__main__":
    main()
