import { AlertTriangle, ArrowUpRight, CheckCircle2, Waves } from "lucide-react";
import type { AlertItem } from "../api/types";
import { translations, type Lang } from "../i18n/translations";

interface EarlyWarningBannerProps {
  alerts: AlertItem[];
  lang: Lang;
  onSelectRegion: (code: string) => void;
}

export function EarlyWarningBanner({
  alerts,
  lang,
  onSelectRegion,
}: EarlyWarningBannerProps) {
  const t = translations[lang];

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 sm:p-6 shadow-xs">
      <div className="flex items-start justify-between gap-2 mb-4">
        <div>
          <h3 className="text-sm font-bold uppercase tracking-wide text-slate-800 flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 text-amber-500" />
            <span>{t.earlyWarningTitle}</span>
          </h3>
          <p className="text-xs text-slate-500 mt-0.5">{t.earlyWarningSubtitle}</p>
        </div>
        <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-slate-700 shrink-0">
          {alerts.length}
        </span>
      </div>

      {alerts.length === 0 ? (
        <div className="flex items-start gap-2.5 rounded-xl bg-emerald-50/70 border border-emerald-200/70 px-4 py-3 text-xs text-emerald-900">
          <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0 mt-0.5" />
          <div>
            <p className="font-semibold">{t.noAlertsTitle}</p>
            <p className="text-emerald-800/90 mt-0.5">{t.noAlertsSubtitle}</p>
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {alerts.slice(0, 6).map((alert) => {
            const isWastewater = alert.alert_type === "wastewater_lead_spike";
            const isHigh = alert.severity === "high";
            return (
              <button
                key={`${alert.region_code}-${alert.pathogen_code}-${alert.alert_type}`}
                type="button"
                onClick={() => onSelectRegion(alert.region_code)}
                className={`text-left rounded-xl border p-4 transition hover:shadow-sm cursor-pointer ${
                  isWastewater
                    ? "border-teal-200 bg-teal-50/40 hover:bg-teal-50/70"
                    : "border-orange-200 bg-orange-50/40 hover:bg-orange-50/70"
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                  <span className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wide text-slate-800">
                    {isWastewater ? (
                      <Waves className="h-3.5 w-3.5 text-teal-700" />
                    ) : (
                      <ArrowUpRight className="h-3.5 w-3.5 text-orange-600" />
                    )}
                    {isWastewater ? t.wastewaterSpikeBadge : t.clinicalSurgeBadge}
                  </span>

                  <div className="flex items-center gap-1.5">
                    <span
                      className={`rounded-full px-2 py-0.5 text-[11px] font-bold ${
                        isHigh
                          ? "bg-rose-100 text-rose-800"
                          : "bg-amber-100 text-amber-800"
                      }`}
                    >
                      {isHigh ? t.severityHigh : t.severityModerate} · +{alert.pct_change.toFixed(0)}%{" "}
                      {t.vsLastWeek}
                    </span>
                  </div>
                </div>
                <p className="text-xs text-slate-800 leading-relaxed">
                  {lang === "fi" ? alert.message_fi : alert.message_en}
                </p>
              </button>
            );
          })}
        </div>
      )}
    </section>
  );
}
