"""Environmental weather context classification using FMI observations."""

from __future__ import annotations

import math

import psycopg

from src.analytics.popometer import get_target_complete_week


def compute_absolute_humidity_g_m3(temp_c: float, rh_pct: float) -> float:
    """Compute absolute humidity (g/m^3) from air temperature (°C) and RH (%) via Magnus-Tetens."""
    saturation_vapor_hpa = 6.112 * math.exp((17.67 * temp_c) / (temp_c + 243.5))
    abs_humidity = (saturation_vapor_hpa * rh_pct * 2.1674) / (273.15 + temp_c)
    return round(abs_humidity, 2)


def classify_weather_context(temp_avg_c: float, rh_avg_pct: float | None) -> dict:
    """Classify weekly weather into honest, non-causal environmental context badges."""
    abs_h = (
        compute_absolute_humidity_g_m3(temp_avg_c, rh_avg_pct) if rh_avg_pct is not None else None
    )

    if temp_avg_c < 0.0 and (abs_h is not None and abs_h < 4.5):
        key = "cold_dry"
        badge_en = (
            f"Cold, dry air ({temp_avg_c:.1f}°C, {abs_h:.1f} g/m³) — winter conditions "
            "favor respiratory virus survival"
        )
        badge_fi = (
            f"Kylmä ja kuiva ilma ({temp_avg_c:.1f} °C, {abs_h:.1f} g/m³) — talviolosuhteet "
            "suosivat hengitystievirusten säilymistä"
        )
    elif temp_avg_c < 0.0:
        key = "subzero"
        badge_en = f"Sub-zero air ({temp_avg_c:.1f}°C) — colder weather increases indoor crowding"
        badge_fi = f"Pakkassää ({temp_avg_c:.1f} °C) — kylmä sää lisää sisätiloissa oleskelua"
    elif temp_avg_c < 8.0:
        key = "chilly"
        badge_en = f"Chilly seasonal air ({temp_avg_c:.1f}°C) — moderate environmental context"
        badge_fi = f"Viileä kausisää ({temp_avg_c:.1f} °C) — tavanomainen ympäristökonteksti"
    else:
        key = "mild"
        badge_en = f"Mild weather ({temp_avg_c:.1f}°C) — low cold-air transmission pressure"
        badge_fi = f"Leuto sää ({temp_avg_c:.1f} °C) — kylmän sään riskitekijät vähäiset"

    return {
        "condition_key": key,
        "abs_humidity_g_m3": abs_h,
        "badge_en": badge_en,
        "badge_fi": badge_fi,
    }


def refresh_weather_context(conn: psycopg.Connection) -> int:
    """Compute environmental context badges for all regions on the latest complete ISO week."""
    target_week, target_iso_week = get_target_complete_week(conn)

    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT region_code, temp_avg_c, temp_min_c, rh_avg_pct
            FROM staging.weather_weekly
            WHERE week_start_date = %s
              AND temp_avg_c IS NOT NULL
            """,
            (target_week,),
        )
        rows = cur.fetchall()

    if not rows:
        return 0

    upsert_rows = []
    for region_code, temp_avg, temp_min, rh_avg in rows:
        t_avg = float(temp_avg)
        t_min = float(temp_min) if temp_min is not None else None
        rh = float(rh_avg) if rh_avg is not None else None
        ctx = classify_weather_context(t_avg, rh)
        upsert_rows.append(
            (
                region_code,
                target_week,
                target_iso_week,
                t_avg,
                t_min,
                rh,
                ctx["abs_humidity_g_m3"],
                ctx["condition_key"],
                ctx["badge_en"],
                ctx["badge_fi"],
            )
        )

    with conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO analytics.weather_context (
                region_code,
                week_start_date,
                iso_week,
                temp_avg_c,
                temp_min_c,
                rh_avg_pct,
                abs_humidity_g_m3,
                condition_key,
                badge_en,
                badge_fi,
                updated_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
            ON CONFLICT (region_code, week_start_date) DO UPDATE SET
                iso_week = EXCLUDED.iso_week,
                temp_avg_c = EXCLUDED.temp_avg_c,
                temp_min_c = EXCLUDED.temp_min_c,
                rh_avg_pct = EXCLUDED.rh_avg_pct,
                abs_humidity_g_m3 = EXCLUDED.abs_humidity_g_m3,
                condition_key = EXCLUDED.condition_key,
                badge_en = EXCLUDED.badge_en,
                badge_fi = EXCLUDED.badge_fi,
                updated_at = NOW()
            """,
            upsert_rows,
        )
    conn.commit()
    return len(upsert_rows)
