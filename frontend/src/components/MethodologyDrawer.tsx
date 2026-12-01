import { ExternalLink, X } from "lucide-react";
import type { MethodologyResponse, RegionMeterSummary } from "../api/types";
import { translations, type Lang } from "../i18n/translations";
import { formatRegionName } from "../utils/regionLabels";

interface MethodologyDrawerProps {
  open: boolean;
  onClose: () => void;
  methodology: MethodologyResponse | null;
  meter: RegionMeterSummary | null;
  lang: Lang;
}

export function MethodologyDrawer({
  open,
  onClose,
  methodology,
  meter,
  lang,
}: MethodologyDrawerProps) {
  const t = translations[lang];
  if (!open) return null;

  const weights = meter?.details?.weights;

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-slate-900/40 backdrop-blur-xs">
      <div className="w-full max-w-xl bg-white h-full overflow-y-auto shadow-2xl p-6 flex flex-col gap-5">
        <div className="flex items-center justify-between border-b border-slate-200 pb-4">
          <h2 className="text-lg font-bold text-slate-900">{t.methodologyTitle}</h2>
          <button
            type="button"
            onClick={onClose}
            aria-label={t.methodologyClose}
            className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-900 cursor-pointer"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {meter && (
          <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 space-y-3">
            <div className="text-xs font-bold uppercase tracking-wider text-slate-700">
              {t.methodologyBreakdown}{" "}
              {formatRegionName(meter.region_code, lang, meter.name_en, meter.name_fi)} ({meter.score}/100)
            </div>

            {meter.components.has_wastewater_data && meter.components.wastewater_score !== null && (
              <SubScoreBar
                label={t.wastewaterWeight}
                weightPct={Math.round((weights?.wastewater ?? 0.45) * 100)}
                value={meter.components.wastewater_score}
                barColor="bg-teal-600"
              />
            )}

            <SubScoreBar
              label={t.clinicalWeight}
              weightPct={Math.round(
                (weights?.clinical ?? (meter.components.has_wastewater_data ? 0.35 : 0.65)) * 100,
              )}
              value={meter.components.clinical_score}
              barColor="bg-sky-600"
            />

            <SubScoreBar
              label={t.momentumWeight}
              weightPct={Math.round(
                (weights?.momentum ?? (meter.components.has_wastewater_data ? 0.2 : 0.35)) * 100,
              )}
              value={meter.components.momentum_score}
              barColor="bg-indigo-500"
            />
          </div>
        )}

        {methodology && (
          <>
            <p className="text-xs text-slate-600 bg-slate-50 border border-slate-200 rounded-xl p-3">
              {methodology.evaluated_week_rule}
            </p>

            <div>
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">
                {t.methodologyWeights}
              </h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                <div className="rounded-xl border border-slate-200 p-3">
                  <div className="font-semibold text-slate-800 mb-1.5">{t.methodologyWithWw}</div>
                  {Object.entries(methodology.weights_with_wastewater).map(([k, v]) => (
                    <div key={k} className="flex justify-between text-slate-600 py-0.5">
                      <span className="capitalize">{k}</span>
                      <span className="font-mono font-semibold">{Math.round(v * 100)}%</span>
                    </div>
                  ))}
                </div>
                <div className="rounded-xl border border-slate-200 p-3">
                  <div className="font-semibold text-slate-800 mb-1.5">{t.methodologyFallback}</div>
                  {Object.entries(methodology.weights_clinical_fallback).map(([k, v]) => (
                    <div key={k} className="flex justify-between text-slate-600 py-0.5">
                      <span className="capitalize">{k}</span>
                      <span className="font-mono font-semibold">{Math.round(v * 100)}%</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            <div>
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">
                {t.methodologyFormulas}
              </h3>
              <div className="space-y-2">
                {Object.entries(methodology.formulas).map(([name, expr]) => (
                  <div key={name} className="rounded-xl bg-slate-900 text-slate-100 p-3 text-xs">
                    <div className="text-teal-300 font-semibold mb-1">{name}</div>
                    <code className="font-mono text-[11px] break-all">{expr}</code>
                  </div>
                ))}
              </div>
            </div>

            {meter?.details?.pathogen_breakdown && (
              <div>
                <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">
                  Per-Virus Sub-Scores
                </h3>
                <div className="overflow-x-auto rounded-xl border border-slate-200">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-50 text-slate-600">
                      <tr>
                        <th className="px-3 py-2 font-semibold">Pathogen</th>
                        <th className="px-3 py-2 font-semibold">WW Sub</th>
                        <th className="px-3 py-2 font-semibold">Clin Sub</th>
                        <th className="px-3 py-2 font-semibold">Mom Sub</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {meter.details.pathogen_breakdown.map((row) => (
                        <tr key={row.pathogen_code}>
                          <td className="px-3 py-2 font-mono">{row.pathogen_code}</td>
                          <td className="px-3 py-2">
                            {row.wastewater_subscore !== null ? row.wastewater_subscore.toFixed(1) : "—"}
                          </td>
                          <td className="px-3 py-2">{row.clinical_subscore.toFixed(1)}</td>
                          <td className="px-3 py-2">{row.momentum_subscore.toFixed(1)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            <div>
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-1.5">
                {t.methodologyWeatherNote}
              </h3>
              <p className="text-xs text-slate-600 leading-relaxed">{methodology.weather_context_note}</p>
            </div>

            <div>
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">
                {t.methodologySources}
              </h3>
              <ul className="space-y-2 text-xs">
                {methodology.sources.map((src) => (
                  <li key={src.url} className="rounded-lg border border-slate-200 px-3 py-2">
                    <a
                      href={src.url}
                      target="_blank"
                      rel="noreferrer"
                      className="font-semibold text-teal-700 hover:underline inline-flex items-center gap-1"
                    >
                      <span>{src.name}</span>
                      <ExternalLink className="h-3 w-3" />
                    </a>
                    <div className="text-[11px] text-slate-500 mt-0.5">{src.license}</div>
                  </li>
                ))}
              </ul>
            </div>
          </>
        )}
      </div>
    </div>
  );
}

function SubScoreBar({
  label,
  weightPct,
  value,
  barColor,
}: {
  label: string;
  weightPct: number;
  value: number;
  barColor: string;
}) {
  return (
    <div>
      <div className="flex items-center justify-between text-xs mb-1">
        <span className="font-medium text-slate-700">
          {label} <span className="text-slate-400">({weightPct}%)</span>
        </span>
        <span className="font-semibold text-slate-900">{value.toFixed(1)}</span>
      </div>
      <div className="h-2 w-full rounded-full bg-slate-200 overflow-hidden">
        <div
          className={`h-full rounded-full ${barColor}`}
          style={{ width: `${Math.max(2, Math.min(100, value))}%` }}
        />
      </div>
    </div>
  );
}
