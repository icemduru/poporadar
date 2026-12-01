import { TrendingDown, TrendingUp, Waves } from "lucide-react";
import type { RegionPathogenSnapshot } from "../api/types";
import { translations, type Lang } from "../i18n/translations";

interface PathogenSnapshotGridProps {
  pathogens: RegionPathogenSnapshot[];
  lang: Lang;
}

export function PathogenSnapshotGrid({ pathogens, lang }: PathogenSnapshotGridProps) {
  const t = translations[lang];

  return (
    <section>
      <h3 className="text-sm font-bold uppercase tracking-wide text-slate-800 mb-3">
        {t.pathogensTitle}
      </h3>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {pathogens.map((p) => {
          const wow = p.wow_change_pct;
          const isUp = wow !== null && wow > 0;
          const isDown = wow !== null && wow < 0;

          return (
            <div
              key={p.pathogen_code}
              className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs flex flex-col justify-between gap-3"
            >
              <div className="flex flex-col gap-1.5">
                <h4 className="font-bold text-slate-900 text-sm leading-snug">
                  {lang === "fi" ? p.name_fi : p.name_en}
                </h4>
                {wow !== null && (
                  <div>
                    <span
                      className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                        isUp
                          ? "bg-rose-50 text-rose-700"
                          : isDown
                            ? "bg-emerald-50 text-emerald-700"
                            : "bg-slate-100 text-slate-600"
                      }`}
                    >
                      {isUp && <TrendingUp className="h-3 w-3" />}
                      {isDown && <TrendingDown className="h-3 w-3" />}
                      {wow > 0 ? `+${wow.toFixed(0)}%` : `${wow.toFixed(0)}%`} {t.vsLastWeek}
                    </span>
                  </div>
                )}
              </div>

              <div className="space-y-1.5 text-xs">
                <div className="flex items-baseline justify-between">
                  <span className="text-slate-500">{t.casesThisWeek}</span>
                  <span className="text-lg font-extrabold text-slate-900">{p.case_count}</span>
                </div>
                <div className="flex items-center justify-between text-slate-600">
                  <span>{t.per100k}</span>
                  <span className="font-semibold text-slate-800">{p.incidence_per_100k.toFixed(2)}</span>
                </div>
                <div className="flex items-center justify-between text-slate-600">
                  <span>{t.rolling4w}</span>
                  <span className="font-semibold text-slate-800">{p.rolling_4w_incidence.toFixed(2)}</span>
                </div>
              </div>

              <div className="pt-2.5 border-t border-slate-100 text-[11px] text-slate-600">
                <div className="flex items-center gap-1.5 font-medium text-teal-800 mb-0.5">
                  <Waves className="h-3.5 w-3.5" />
                  <span>{t.wastewaterRna}</span>
                </div>
                {p.pathogen_code === "rsv" ? (
                  <span className="text-slate-400">{t.notMonitoredWastewater}</span>
                ) : p.wastewater_rna !== null ? (
                  <div className="space-y-0.5">
                    <div className="font-semibold text-slate-800">
                      {Math.round(p.wastewater_rna).toLocaleString()}
                    </div>
                    {p.wastewater_wow_pct !== null && (
                      <div className="text-slate-500">
                        {p.wastewater_wow_pct > 0 ? "+" : ""}
                        {p.wastewater_wow_pct.toFixed(0)}% {t.vsLastWeek}
                      </div>
                    )}
                  </div>
                ) : (
                  <span className="text-slate-500">
                    {p.wastewater_result || t.noRecentSample}
                  </span>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
