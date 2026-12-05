import { Activity, CloudSnow, Droplets, Globe, Info } from "lucide-react";
import type { RegionDetailResponse, RegionMeterSummary } from "../api/types";
import { translations, type Lang } from "../i18n/translations";
import { formatRegionName } from "../utils/regionLabels";

interface PopoMeterCardProps {
  meter: RegionMeterSummary;
  detail: RegionDetailResponse | null;
  lang: Lang;
  onSelectFinland: () => void;
}

const TIER_STYLES: Record<string, { badge: string; stroke: string }> = {
  green: {
    badge: "bg-emerald-100 text-emerald-800 border-emerald-200",
    stroke: "#10b981",
  },
  yellow: {
    badge: "bg-amber-100 text-amber-800 border-amber-200",
    stroke: "#f59e0b",
  },
  orange: {
    badge: "bg-orange-100 text-orange-800 border-orange-200",
    stroke: "#f97316",
  },
  red: {
    badge: "bg-rose-100 text-rose-800 border-rose-200",
    stroke: "#e11d48",
  },
};

const VIRUS_LABELS: Record<string, { en: string; fi: string }> = {
  influenza_a: { en: "Influenza A", fi: "Influenssa A" },
  influenza_b: { en: "Influenza B", fi: "Influenssa B" },
  rsv: { en: "Respiratory Syncytial Virus (RSV)", fi: "RS-virus (RSV)" },
  sars_cov_2: { en: "Coronavirus SARS-CoV-2", fi: "Koronavirus SARS-CoV-2" },
};

export function PopoMeterCard({ meter, detail, lang, onSelectFinland }: PopoMeterCardProps) {
  const t = translations[lang];
  const style = TIER_STYLES[meter.color] || TIER_STYLES.yellow;
  const regionTitle = formatRegionName(
    meter.region_code,
    lang,
    meter.name_en,
    meter.name_fi,
  );
  const officialTitle = lang === "fi" ? meter.name_fi : meter.name_en;
  const tierLabel = lang === "fi" ? meter.label_fi : meter.label_en;
  const tierDesc = lang === "fi" ? meter.description_fi : meter.description_en;

  const radius = 70;
  const halfCirc = Math.PI * radius;
  const progress = (Math.max(0, Math.min(100, meter.score)) / 100) * halfCirc;

  const weather = detail?.weather;
  const dominantLabel = meter.dominant_pathogen
    ? VIRUS_LABELS[meter.dominant_pathogen]?.[lang] ?? meter.dominant_pathogen
    : "—";

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs flex flex-col justify-between gap-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <span className="text-xs font-semibold uppercase tracking-wider text-teal-700">
            {t.popoMeterTitle}
          </span>
          <h2 className="text-2xl font-bold text-slate-900 mt-0.5">{regionTitle}</h2>
          {officialTitle !== regionTitle && meter.region_code !== "FI" && (
            <p className="text-[11px] text-slate-400">{officialTitle}</p>
          )}
          {detail && (
            <p className="text-xs text-slate-500 mt-1">
              {t.population}: {detail.region.population.toLocaleString(lang === "fi" ? "fi-FI" : "en-US")} •{" "}
              {t.evaluatedWeek}: {detail.as_of_week}
            </p>
          )}
        </div>

        {meter.region_code !== "FI" && (
          <button
            type="button"
            onClick={onSelectFinland}
            className="inline-flex items-center gap-1.5 rounded-lg border border-teal-200 bg-teal-50 px-3 py-1.5 text-xs font-semibold text-teal-800 hover:bg-teal-100 transition cursor-pointer"
          >
            <Globe className="h-3.5 w-3.5" />
            <span>{t.showAllFinland}</span>
          </button>
        )}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 items-center">
        {/* Visual Gauge */}
        <div className="flex flex-col items-center justify-center rounded-xl bg-slate-50/80 border border-slate-100 p-5">
          <svg viewBox="0 0 180 105" className="w-52 h-28 overflow-visible" aria-label={`PöpöMeter ${meter.score}`}>
            <path
              d="M 20 90 A 70 70 0 0 1 160 90"
              fill="none"
              stroke="#e2e8f0"
              strokeWidth="14"
              strokeLinecap="round"
            />
            <path
              d="M 20 90 A 70 70 0 0 1 160 90"
              fill="none"
              stroke={style.stroke}
              strokeWidth="14"
              strokeLinecap="round"
              strokeDasharray={`${progress} ${halfCirc}`}
            />
            <text
              x="90"
              y="76"
              textAnchor="middle"
              className="fill-slate-900 text-3xl font-extrabold"
            >
              {meter.score}
            </text>
            <text x="90" y="94" textAnchor="middle" className="fill-slate-400 text-[11px] font-medium">
              / 100
            </text>
          </svg>

          <span className={`mt-2 rounded-full border px-3 py-1 text-xs font-bold ${style.badge}`}>
            {tierLabel}
          </span>
          <p className="mt-2 text-center text-sm text-slate-600">{tierDesc}</p>
        </div>

        {/* Visual Signal Bars + Most Active Virus + Weather */}
        <div className="space-y-3.5">
          <div className="rounded-xl border border-slate-200/80 bg-slate-50/70 px-3.5 py-2.5 text-xs">
            <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500 flex items-center gap-1.5">
              <Activity className="h-3.5 w-3.5 text-teal-600" />
              <span>{t.dominantPathogen}</span>
            </div>
            <div className="mt-1 text-sm font-bold text-slate-900">{dominantLabel}</div>
          </div>

          {!meter.components.has_wastewater_data && (
            <div className="flex items-start gap-2 rounded-lg bg-slate-100 px-3 py-2 text-[11px] text-slate-600">
              <Info className="h-3.5 w-3.5 text-slate-500 shrink-0 mt-0.5" />
              <span>{t.clinicalOnlyBadge}</span>
            </div>
          )}

          {meter.components.has_wastewater_data && meter.components.wastewater_score !== null && (
            <SignalBar
              label={t.wastewaterWeight}
              value={meter.components.wastewater_score}
              barColor="bg-teal-600"
            />
          )}

          <SignalBar
            label={t.clinicalWeight}
            value={meter.components.clinical_score}
            barColor="bg-sky-600"
          />

          <SignalBar
            label={t.momentumWeight}
            value={meter.components.momentum_score}
            barColor="bg-indigo-500"
          />

          {weather && (
            <div className="rounded-xl border border-sky-200/80 bg-sky-50/70 px-3.5 py-2.5 text-xs text-sky-950">
              <div className="flex items-center justify-between gap-2 font-semibold">
                <span className="inline-flex items-center gap-1.5">
                  <CloudSnow className="h-3.5 w-3.5 text-sky-700" />
                  {t.weatherContextTitle}
                </span>
                {weather.abs_humidity_g_m3 !== null && (
                  <span className="inline-flex items-center gap-1 text-[11px] font-medium text-sky-800">
                    <Droplets className="h-3 w-3" />
                    {weather.abs_humidity_g_m3.toFixed(1)} g/m³
                  </span>
                )}
              </div>
              <p className="mt-1 text-sky-900 leading-relaxed">
                {lang === "fi" ? weather.badge_fi : weather.badge_en}
              </p>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}

function SignalBar({
  label,
  value,
  barColor,
}: {
  label: string;
  value: number;
  barColor: string;
}) {
  return (
    <div>
      <div className="flex items-center justify-between text-xs mb-1">
        <span className="font-medium text-slate-700">{label}</span>
        <span className="font-semibold text-slate-900">{Math.round(value)} / 100</span>
      </div>
      <div className="h-2 w-full rounded-full bg-slate-100 overflow-hidden">
        <div
          className={`h-full rounded-full ${barColor}`}
          style={{ width: `${Math.max(3, Math.min(100, value))}%` }}
        />
      </div>
    </div>
  );
}
