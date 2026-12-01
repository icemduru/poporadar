import { translations, type Lang } from "../i18n/translations";

interface AttributionFooterProps {
  attribution: string;
  lang: Lang;
}

export function AttributionFooter({ attribution, lang }: AttributionFooterProps) {
  const t = translations[lang];

  return (
    <footer className="mt-10 border-t border-slate-200 bg-white">
      <div className="mx-auto max-w-6xl px-4 py-6 sm:px-6 text-xs text-slate-500 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
        <div>
          <p className="font-medium text-slate-700">{attribution}</p>
          <p className="text-[11px] text-slate-400 mt-0.5">
            v0.1-alpha • {t.mapAttribution} •{" "}
            <a
              href="https://github.com/icemduru/poporadar"
              target="_blank"
              rel="noreferrer"
              className="text-teal-700 hover:underline font-medium"
            >
              github.com/icemduru/poporadar
            </a>
          </p>
        </div>
        <p>{t.disclaimer}</p>
      </div>
    </footer>
  );
}
