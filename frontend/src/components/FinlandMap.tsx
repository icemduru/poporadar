import { useEffect, useMemo, useState } from "react";
import { MapPin, RotateCcw, Waves } from "lucide-react";
import type { RegionMeterSummary } from "../api/types";
import { translations, type Lang } from "../i18n/translations";
import { formatRegionName } from "../utils/regionLabels";

interface GeoFeature {
  properties: {
    hyvinvointialue: string;
    nimi?: string;
    name?: string;
  };
  geometry: {
    type: "Polygon" | "MultiPolygon";
    coordinates: number[][][] | number[][][][];
  };
}

interface GeoJsonCollection {
  features: GeoFeature[];
}

interface FinlandMapProps {
  regions: RegionMeterSummary[];
  selectedRegion: string;
  onSelectRegion: (code: string) => void;
  lang: Lang;
}

const FILL_BY_COLOR: Record<string, { base: string; hover: string }> = {
  green: { base: "#6ee7b7", hover: "#10b981" },
  yellow: { base: "#fcd34d", hover: "#f59e0b" },
  orange: { base: "#fdba74", hover: "#f97316" },
  red: { base: "#fda4af", hover: "#e11d48" },
};

const SVG_W = 360;
const SVG_H = 500;
const PAD = 14;
const COS_MID_LAT = Math.cos((64.5 * Math.PI) / 180);

function ringToPath(
  ring: number[][],
  project: (lon: number, lat: number) => [number, number],
): string {
  if (ring.length === 0) return "";
  return (
    ring
      .map(([lon, lat], idx) => {
        const [x, y] = project(lon, lat);
        return `${idx === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`;
      })
      .join(" ") + " Z"
  );
}

function geometryToSvgPath(
  geometry: GeoFeature["geometry"],
  project: (lon: number, lat: number) => [number, number],
): string {
  if (geometry.type === "Polygon") {
    const coords = geometry.coordinates as number[][][];
    return coords.map((ring) => ringToPath(ring, project)).join(" ");
  }
  const multi = geometry.coordinates as number[][][][];
  return multi
    .map((poly) => poly.map((ring) => ringToPath(ring, project)).join(" "))
    .join(" ");
}

export function FinlandMap({
  regions,
  selectedRegion,
  onSelectRegion,
  lang,
}: FinlandMapProps) {
  const t = translations[lang];
  const [geojson, setGeojson] = useState<GeoJsonCollection | null>(null);
  const [hoveredCode, setHoveredCode] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetch("/data/finland_regions.geojson")
      .then((res) => res.json())
      .then((data: GeoJsonCollection) => {
        if (!cancelled) setGeojson(data);
      })
      .catch(() => {
        if (!cancelled) setGeojson(null);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const regionByCode = useMemo(() => {
    const map = new Map<string, RegionMeterSummary>();
    for (const r of regions) map.set(r.region_code, r);
    return map;
  }, [regions]);

  const projectedPaths = useMemo(() => {
    if (!geojson) return [];
    let minX = Infinity;
    let maxX = -Infinity;
    let minY = Infinity;
    let maxY = -Infinity;

    const visitRing = (ring: number[][]) => {
      for (const [lon, lat] of ring) {
        const px = lon * COS_MID_LAT;
        const py = lat;
        if (px < minX) minX = px;
        if (px > maxX) maxX = px;
        if (py < minY) minY = py;
        if (py > maxY) maxY = py;
      }
    };

    for (const f of geojson.features) {
      if (f.geometry.type === "Polygon") {
        (f.geometry.coordinates as number[][][]).forEach(visitRing);
      } else {
        (f.geometry.coordinates as number[][][][]).forEach((poly) => poly.forEach(visitRing));
      }
    }

    const spanX = maxX - minX || 1;
    const spanY = maxY - minY || 1;
    const scale = Math.min((SVG_W - PAD * 2) / spanX, (SVG_H - PAD * 2) / spanY);
    const offsetX = (SVG_W - spanX * scale) / 2;
    const offsetY = (SVG_H - spanY * scale) / 2;

    const project = (lon: number, lat: number): [number, number] => {
      const x = offsetX + (lon * COS_MID_LAT - minX) * scale;
      const y = offsetY + (maxY - lat) * scale;
      return [x, y];
    };

    return geojson.features.map((f) => ({
      code: f.properties.hyvinvointialue,
      d: geometryToSvgPath(f.geometry, project),
    }));
  }, [geojson]);

  const activePreviewCode = hoveredCode ?? (selectedRegion !== "FI" ? selectedRegion : null);
  const activePreview = activePreviewCode ? regionByCode.get(activePreviewCode) : null;

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs flex flex-col justify-between gap-3 h-full">
      <div className="flex items-start justify-between gap-2">
        <div>
          <h3 className="text-sm font-bold uppercase tracking-wide text-slate-800 flex items-center gap-1.5">
            <MapPin className="h-4 w-4 text-teal-600" />
            <span>{t.mapTitle}</span>
          </h3>
          <p className="text-xs text-slate-500 mt-0.5">{t.mapHint}</p>
        </div>

        {selectedRegion !== "FI" && (
          <button
            type="button"
            onClick={() => onSelectRegion("FI")}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-[11px] font-semibold text-slate-700 hover:bg-slate-100 cursor-pointer"
          >
            <RotateCcw className="h-3 w-3" />
            <span>{t.mapResetFinland}</span>
          </button>
        )}
      </div>

      {/* Hover / Selected Readout Pill */}
      <div className="min-h-[46px] rounded-xl bg-slate-50 border border-slate-200/80 px-3.5 py-2 flex items-center justify-between gap-2 text-xs">
        {activePreview ? (
          <>
            <div className="min-w-0">
              <div className="font-bold text-slate-900 truncate">
                {formatRegionName(
                  activePreview.region_code,
                  lang,
                  activePreview.name_en,
                  activePreview.name_fi,
                )}
              </div>
              <div className="text-[11px] text-slate-500 flex items-center gap-1.5">
                <span>{lang === "fi" ? activePreview.label_fi : activePreview.label_en}</span>
                {activePreview.components.has_wastewater_data && (
                  <span className="inline-flex items-center gap-0.5 text-teal-700 font-medium">
                    <Waves className="h-3 w-3" />
                    WW
                  </span>
                )}
              </div>
            </div>
            <span className="rounded-lg bg-slate-900 text-white px-2.5 py-1 text-sm font-extrabold shrink-0">
              {activePreview.score}
            </span>
          </>
        ) : (
          <span className="text-slate-500">{t.mapHoverPrompt}</span>
        )}
      </div>

      {/* SVG Choropleth */}
      <div className="flex-1 flex items-center justify-center py-1">
        {!geojson ? (
          <div className="text-xs text-slate-400 py-16">{t.mapLoading}</div>
        ) : (
          <svg
            viewBox={`0 0 ${SVG_W} ${SVG_H}`}
            className="w-full max-w-[300px] h-auto max-h-[380px] select-none"
            role="img"
            aria-label={t.mapTitle}
          >
            {projectedPaths.map(({ code, d }) => {
              const reg = regionByCode.get(code);
              const palette = FILL_BY_COLOR[reg?.color || "green"] || FILL_BY_COLOR.green;
              const isSelected = selectedRegion === code;
              const isHovered = hoveredCode === code;

              return (
                <path
                  key={code}
                  d={d}
                  fill={isSelected || isHovered ? palette.hover : palette.base}
                  stroke={isSelected ? "#0f172a" : "#ffffff"}
                  strokeWidth={isSelected ? 2 : 0.9}
                  strokeLinejoin="round"
                  className="transition-colors duration-150 cursor-pointer"
                  onMouseEnter={() => setHoveredCode(code)}
                  onMouseLeave={() => setHoveredCode(null)}
                  onClick={() => onSelectRegion(code)}
                />
              );
            })}
          </svg>
        )}
      </div>

      {/* Tier Color Legend */}
      <div className="grid grid-cols-2 gap-1.5 pt-2 border-t border-slate-100 text-[11px] text-slate-600">
        <LegendItem color="#6ee7b7" label={t.legendAllClear} />
        <LegendItem color="#fcd34d" label={t.legendSniffle} />
        <LegendItem color="#fdba74" label={t.legendTea} />
        <LegendItem color="#fda4af" label={t.legendPeak} />
      </div>
    </section>
  );
}

function LegendItem({ color, label }: { color: string; label: string }) {
  return (
    <div className="flex items-center gap-1.5">
      <span className="h-2.5 w-2.5 rounded-xs shrink-0 border border-black/10" style={{ backgroundColor: color }} />
      <span className="truncate">{label}</span>
    </div>
  );
}
