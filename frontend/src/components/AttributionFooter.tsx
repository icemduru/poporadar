import { Calculator, Code2, ExternalLink } from "lucide-react";
import { API_BASE_URL } from "../api/client";
import { translations, type Lang } from "../i18n/translations";

interface AttributionFooterProps {
  attribution: string;
  lang: Lang;
  onOpenMath: () => void;
}

export function AttributionFooter({ attribution, lang, onOpenMath }: AttributionFooterProps) {
  const t = translations[lang];

  return (
    <footer className="mt-8 border-t border-slate-200 bg-white">
      <div className="mx-auto max-w-6xl px-4 py-6 sm:px-6 space-y-4">
        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={onOpenMath}
            className="inline-flex items-center gap-1.5 rounded-lg border border-teal-200 bg-teal-50 px-3 py-1.5 text-xs font-semibold text-teal-800 hover:bg-teal-100 transition cursor-pointer"
          >
            <Calculator className="h-3.5 w-3.5" />
            <span>{t.showTheMath}</span>
          </button>

          <a
            href="https://github.com/icemduru/poporadar"
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100 transition"
          >
            <Code2 className="h-3.5 w-3.5 text-slate-600" />
            <span>{t.githubRepo}</span>
          </a>

          <a
            href={`${API_BASE_URL}/docs`}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800 transition"
          >
            <span>{t.apiDocs}</span>
            <ExternalLink className="h-3 w-3" />
          </a>
        </div>

        <div className="text-xs text-slate-500 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <div>
            <p className="font-medium text-slate-700">{attribution}</p>
            <p className="text-[11px] text-slate-400 mt-0.5">{t.mapAttribution}</p>
          </div>
          <p>{t.disclaimer}</p>
        </div>
      </div>
    </footer>
  );
}
