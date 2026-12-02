import { Activity, Globe } from "lucide-react";
import type { RegionMeterSummary } from "../api/types";
import { translations, type Lang } from "../i18n/translations";
import { formatRegionName } from "../utils/regionLabels";

interface HeaderProps {
  lang: Lang;
  onToggleLang: () => void;
  selectedRegion: string;
  onSelectRegion: (code: string) => void;
  regions: RegionMeterSummary[];
  asOfWeek: string;
}

export function Header({
  lang,
  onToggleLang,
  selectedRegion,
  onSelectRegion,
  regions,
  asOfWeek,
}: HeaderProps) {
  const t = translations[lang];

  return (
    <header className="border-b border-slate-200 bg-white/95 backdrop-blur sticky top-0 z-30">
      <div className="mx-auto max-w-6xl px-4 py-3 sm:px-6 flex flex-col gap-2.5 md:flex-row md:items-center md:justify-between">
        {/* Top Row: Brand on left, Language toggle always top-right */}
        <div className="flex items-center justify-between gap-3">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="h-9 w-9 rounded-xl bg-teal-600 text-white flex items-center justify-center shadow-xs shrink-0">
              <Activity className="h-5 w-5" />
            </div>
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <h1 className="text-lg font-bold tracking-tight text-slate-900">PöpöRadar</h1>
                <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-600">
                  {asOfWeek}
                </span>
              </div>
              <p className="text-xs text-slate-500 truncate">{t.brandSubtitle}</p>
            </div>
          </div>

          <button
            type="button"
            onClick={onToggleLang}
            className="md:hidden inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100 transition cursor-pointer shrink-0"
          >
            <Globe className="h-3.5 w-3.5 text-teal-600" />
            <span>{lang === "en" ? "FI" : "EN"}</span>
          </button>
        </div>

        {/* Region Selector + Desktop Language Toggle (Top-Right) */}
        <div className="flex items-center gap-2.5">
          <label className="flex items-center gap-2 text-xs font-medium text-slate-600 flex-1 md:flex-initial">
            <span className="shrink-0">{t.regionLabel}:</span>
            <select
              value={selectedRegion}
              onChange={(e) => onSelectRegion(e.target.value)}
              className="w-full md:w-auto rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm font-medium text-slate-800 shadow-xs focus:border-teal-600 focus:outline-none"
            >
              <option value="FI">{t.backToFinland}</option>
              {regions.map((r) => (
                <option key={r.region_code} value={r.region_code}>
                  {formatRegionName(r.region_code, lang, r.name_en, r.name_fi)} ({r.score})
                </option>
              ))}
            </select>
          </label>

          <button
            type="button"
            onClick={onToggleLang}
            className="hidden md:inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100 transition cursor-pointer shrink-0"
          >
            <Globe className="h-3.5 w-3.5 text-teal-600" />
            <span>{lang === "en" ? "FI" : "EN"}</span>
          </button>
        </div>
      </div>
    </header>
  );
}
