import { useState } from "react";
import { CheckCircle2, ChevronDown, ChevronUp, Database } from "lucide-react";
import type { HealthResponse } from "../api/types";
import { translations, type Lang } from "../i18n/translations";

interface PipelineStatusBarProps {
  health: HealthResponse | null;
  lang: Lang;
}

export function PipelineStatusBar({ health, lang }: PipelineStatusBarProps) {
  const [expanded, setExpanded] = useState(false);
  const t = translations[lang];

  if (!health) return null;

  const passed = health.quality_checks.filter((c) => c.status === "pass").length;
  const total = health.quality_checks.length;
  const isOk = health.status === "ok";
  const syncText = health.last_sync_at
    ? new Date(health.last_sync_at).toLocaleString(lang === "fi" ? "fi-FI" : "en-GB", {
        dateStyle: "medium",
        timeStyle: "short",
      })
    : "—";

  return (
    <div className="rounded-xl border border-slate-200 bg-white px-4 py-2.5 shadow-xs">
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
        <div className="flex flex-wrap items-center gap-3">
          <span className="inline-flex items-center gap-1.5 font-semibold text-slate-800">
            <span
              className={`h-2 w-2 rounded-full ${
                isOk ? "bg-emerald-500" : "bg-amber-500"
              }`}
            />
            {isOk ? t.pipelineHealthy : t.pipelineDegraded}
          </span>
          <span className="text-slate-300">•</span>
          <span className="inline-flex items-center gap-1 text-slate-600">
            <Database className="h-3.5 w-3.5 text-slate-400" />
            {t.lastSync}: <strong className="font-medium text-slate-800">{syncText}</strong>
          </span>
          <span className="text-slate-300">•</span>
          <span className="inline-flex items-center gap-1 text-emerald-700 font-medium">
            <CheckCircle2 className="h-3.5 w-3.5" />
            {passed}/{total} {t.checksPassed}
          </span>
        </div>

        <button
          type="button"
          onClick={() => setExpanded((prev) => !prev)}
          className="inline-flex items-center gap-1 font-medium text-teal-700 hover:text-teal-900 cursor-pointer"
        >
          <span>{expanded ? t.hideChecks : t.viewChecks}</span>
          {expanded ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
        </button>
      </div>

      {expanded && (
        <div className="mt-3 pt-3 border-t border-slate-100 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2">
          {health.quality_checks.map((chk) => (
            <div
              key={chk.check_name}
              className="rounded-lg bg-slate-50 px-2.5 py-2 border border-slate-200/70 text-xs"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-[11px] text-slate-700 truncate">
                  {chk.check_name}
                </span>
                <span
                  className={`rounded px-1.5 py-0.5 text-[10px] font-bold uppercase ${
                    chk.status === "pass"
                      ? "bg-emerald-100 text-emerald-800"
                      : "bg-amber-100 text-amber-800"
                  }`}
                >
                  {chk.status}
                </span>
              </div>
              <div className="mt-1 text-[11px] text-slate-500">{chk.observed_value}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
