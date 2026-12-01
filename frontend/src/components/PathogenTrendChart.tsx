import { useEffect, useState } from "react";
import {
  Bar,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Activity, Waves } from "lucide-react";
import { apiClient } from "../api/client";
import type { PathogenTrendsResponse, WeeklyTrendPoint } from "../api/types";
import { translations, type Lang } from "../i18n/translations";
import { formatRegionName } from "../utils/regionLabels";

interface PathogenTrendChartProps {
  selectedRegion: string;
  lang: Lang;
}

const PATHOGEN_TABS = [
  { code: "influenza_a", en: "Influenza A", fi: "Influenssa A" },
  { code: "sars_cov_2", en: "SARS-CoV-2", fi: "SARS-CoV-2" },
  { code: "rsv", en: "RSV", fi: "RS-virus (RSV)" },
  { code: "influenza_b", en: "Influenza B", fi: "Influenssa B" },
];

export function PathogenTrendChart({ selectedRegion, lang }: PathogenTrendChartProps) {
  const t = translations[lang];
  const [pathogen, setPathogen] = useState<string>("influenza_a");
  const [weeks, setWeeks] = useState<12 | 26>(12);
  const [data, setData] = useState<PathogenTrendsResponse | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    apiClient
      .getPathogenTrends(pathogen, selectedRegion, weeks)
      .then((res) => {
        if (!cancelled) setData(res);
      })
      .catch(() => {
        if (!cancelled) setData(null);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [pathogen, selectedRegion, weeks]);

  const series = data?.series ?? [];
  const hasNumericWastewater = series.some((pt) => pt.wastewater_rna !== null);
  const qualitativePoints = series.filter((pt) => pt.wastewater_result !== null);
  const hasQualitativeWastewater = !hasNumericWastewater && qualitativePoints.length > 0;
  const regionLabel = data
    ? formatRegionName(data.region.region_code, lang, data.region.name_en, data.region.name_fi)
    : selectedRegion;

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 sm:p-6 shadow-xs space-y-4">
      <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
        <div>
          <h3 className="text-sm font-bold uppercase tracking-wide text-slate-800 flex items-center gap-2">
            <Activity className="h-4 w-4 text-sky-600" />
            <span>
              {t.trendsTitle} — {regionLabel}
            </span>
          </h3>
          <p className="text-xs text-slate-500 mt-0.5">{t.trendsSubtitle}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex rounded-xl bg-slate-100 p-1">
            {PATHOGEN_TABS.map((tab) => {
              const active = pathogen === tab.code;
              return (
                <button
                  key={tab.code}
                  type="button"
                  onClick={() => setPathogen(tab.code)}
                  className={`rounded-lg px-2.5 py-1 text-xs font-semibold transition cursor-pointer ${
                    active
                      ? "bg-white text-slate-900 shadow-xs"
                      : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  {lang === "fi" ? tab.fi : tab.en}
                </button>
              );
            })}
          </div>

          <div className="inline-flex rounded-xl bg-slate-100 p-1">
            {([12, 26] as const).map((w) => (
              <button
                key={w}
                type="button"
                onClick={() => setWeeks(w)}
                className={`rounded-lg px-2.5 py-1 text-xs font-semibold transition cursor-pointer ${
                  weeks === w
                    ? "bg-slate-900 text-white"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                {w === 12 ? t.weeks12 : t.weeks26}
              </button>
            ))}
          </div>
        </div>
      </div>

      {!loading && !hasNumericWastewater && (
        <div
          className={`flex flex-col gap-2 rounded-xl border px-3.5 py-2.5 text-[11px] ${
            hasQualitativeWastewater
              ? "bg-teal-50/70 border-teal-200 text-teal-950"
              : "bg-slate-50 border-slate-200 text-slate-600"
          }`}
        >
          <div className="flex items-center gap-1.5">
            <Waves className="h-3.5 w-3.5 shrink-0" />
            <span>{hasQualitativeWastewater ? t.trendsQualitativeOnly : t.trendsNoWastewater}</span>
          </div>
          {hasQualitativeWastewater && (
            <div className="flex flex-wrap gap-1.5">
              {qualitativePoints.slice(-8).map((pt) => {
                const detected = pt.wastewater_result?.startsWith("Detected");
                return (
                  <span
                    key={pt.iso_week}
                    className={`rounded-md px-2 py-0.5 text-[10px] font-semibold border ${
                      detected
                        ? "bg-amber-100/90 text-amber-900 border-amber-200"
                        : "bg-white text-slate-600 border-slate-200"
                    }`}
                  >
                    {pt.iso_week.replace(/^\d{4}-/, "")}: {pt.wastewater_result}
                  </span>
                );
              })}
            </div>
          )}
        </div>
      )}

      <div className="h-72 w-full">
        {loading ? (
          <div className="h-full flex items-center justify-center text-xs text-slate-400">
            {t.trendsLoading}
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={series} margin={{ top: 10, right: 12, left: -12, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
              <XAxis
                dataKey="iso_week"
                tick={{ fontSize: 11, fill: "#64748b" }}
                tickFormatter={(val: string) => val.replace(/^\d{4}-/, "")}
              />
              <YAxis
                yAxisId="left"
                tick={{ fontSize: 11, fill: "#0284c7" }}
                axisLine={false}
                tickLine={false}
              />
              {hasNumericWastewater && (
                <YAxis
                  yAxisId="right"
                  orientation="right"
                  tick={{ fontSize: 11, fill: "#0d9488" }}
                  axisLine={false}
                  tickLine={false}
                  tickFormatter={(v: number) => (v >= 1000 ? `${Math.round(v / 1000)}k` : String(v))}
                />
              )}
              <Tooltip
                content={({ active, payload }) => {
                  if (!active || !payload || payload.length === 0) return null;
                  const pt = payload[0].payload as WeeklyTrendPoint;
                  return (
                    <div className="rounded-xl border border-slate-200 bg-white/95 p-3 shadow-lg text-xs space-y-1">
                      <div className="font-bold text-slate-900">{pt.iso_week}</div>
                      <div className="text-slate-600">
                        {t.seriesCases}: <strong className="text-slate-900">{pt.case_count}</strong>
                      </div>
                      <div className="text-sky-700">
                        {t.seriesIncidence}: <strong>{pt.incidence_per_100k.toFixed(2)}</strong>
                      </div>
                      <div className="text-sky-900">
                        {t.seriesRolling4w}: <strong>{pt.rolling_4w_incidence.toFixed(2)}</strong>
                      </div>
                      {pt.wastewater_rna !== null ? (
                        <div className="text-teal-700">
                          {t.seriesWastewater}:{" "}
                          <strong>{Math.round(pt.wastewater_rna).toLocaleString()}</strong>
                        </div>
                      ) : pt.wastewater_result ? (
                        <div className="text-teal-700">
                          {t.wastewaterRna}: <strong>{pt.wastewater_result}</strong>
                        </div>
                      ) : null}
                      {pt.temp_avg_c !== null && (
                        <div className="text-slate-500 pt-1 border-t border-slate-100">
                          {t.seriesTemp}: <strong>{pt.temp_avg_c.toFixed(1)}°C</strong>
                        </div>
                      )}
                    </div>
                  );
                }}
              />
              <Legend wrapperStyle={{ fontSize: "12px" }} />
              <Bar
                yAxisId="left"
                dataKey="incidence_per_100k"
                name={t.seriesIncidence}
                fill="#bae6fd"
                radius={[4, 4, 0, 0]}
              />
              <Line
                yAxisId="left"
                type="monotone"
                dataKey="rolling_4w_incidence"
                name={t.seriesRolling4w}
                stroke="#0284c7"
                strokeWidth={2.5}
                dot={false}
              />
              {hasNumericWastewater && (
                <Line
                  yAxisId="right"
                  type="monotone"
                  dataKey="wastewater_rna"
                  name={t.seriesWastewater}
                  stroke="#0d9488"
                  strokeWidth={2.5}
                  dot={{ r: 3, fill: "#0d9488" }}
                  connectNulls
                />
              )}
            </ComposedChart>
          </ResponsiveContainer>
        )}
      </div>
    </section>
  );
}
