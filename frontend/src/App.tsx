import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Activity,
  ChevronDown,
  ChevronUp,
  Flame,
  Info,
  RefreshCw,
  ShieldCheck,
  Waves,
} from "lucide-react";
import { apiClient } from "./api/client";
import type {
  AlertsResponse,
  HealthResponse,
  MeterResponse,
  MethodologyResponse,
  RegionDetailResponse,
} from "./api/types";
import { AttributionFooter } from "./components/AttributionFooter";
import { EarlyWarningBanner } from "./components/EarlyWarningBanner";
import { FinlandMap } from "./components/FinlandMap";
import { Header } from "./components/Header";
import { MethodologyDrawer } from "./components/MethodologyDrawer";
import { PathogenSnapshotGrid } from "./components/PathogenSnapshotGrid";
import { PathogenTrendChart } from "./components/PathogenTrendChart";
import { PipelineStatusBar } from "./components/PipelineStatusBar";
import { PopoMeterCard } from "./components/PopoMeterCard";
import { translations, type Lang } from "./i18n/translations";
import { formatRegionName } from "./utils/regionLabels";

export function App() {
  const [lang, setLang] = useState<Lang>("en");
  const [selectedRegion, setSelectedRegion] = useState<string>("90");
  const [aboutOpen, setAboutOpen] = useState(false);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [meter, setMeter] = useState<MeterResponse | null>(null);
  const [alerts, setAlerts] = useState<AlertsResponse | null>(null);
  const [methodology, setMethodology] = useState<MethodologyResponse | null>(null);
  const [regionDetail, setRegionDetail] = useState<RegionDetailResponse | null>(null);
  const [mathOpen, setMathOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadBaseData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [healthData, meterData, alertsData, methData] = await Promise.all([
        apiClient.getHealth(),
        apiClient.getMeter(),
        apiClient.getAlerts(),
        apiClient.getMethodology(),
      ]);
      setHealth(healthData);
      setMeter(meterData);
      setAlerts(alertsData);
      setMethodology(methData);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unknown API error");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadBaseData();
  }, [loadBaseData]);

  useEffect(() => {
    let cancelled = false;
    apiClient
      .getRegionDetail(selectedRegion)
      .then((detail) => {
        if (!cancelled) setRegionDetail(detail);
      })
      .catch(() => {
        if (!cancelled) setRegionDetail(null);
      });
    return () => {
      cancelled = true;
    };
  }, [selectedRegion]);

  const highlights = useMemo(() => {
    if (!meter || meter.regions.length === 0) return null;
    const sorted = [...meter.regions].sort((a, b) => a.score - b.score);
    const calmest = sorted[0];
    const highest = sorted[sorted.length - 1];
    const wwCount = meter.regions.filter((r) => r.components.has_wastewater_data).length;
    return { calmest, highest, wwCount, total: meter.regions.length };
  }, [meter]);

  const t = translations[lang];

  if (loading) {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center gap-3 bg-slate-50 text-slate-600 text-sm">
        <div className="h-10 w-10 rounded-xl bg-teal-600/10 text-teal-700 flex items-center justify-center animate-pulse">
          <Activity className="h-5 w-5" />
        </div>
        <span>{t.loading}</span>
      </div>
    );
  }

  if (error || !meter) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50 px-4">
        <div className="max-w-md w-full rounded-2xl border border-rose-200 bg-white p-6 shadow-sm space-y-3">
          <h2 className="text-lg font-bold text-slate-900">{t.backendErrorTitle}</h2>
          <p className="text-xs text-rose-700 font-mono bg-rose-50 rounded-lg px-3 py-2">{error}</p>
          <p className="text-xs text-slate-600">{t.backendErrorHint}</p>
          <pre className="text-xs bg-slate-900 text-slate-100 rounded-lg p-3 overflow-x-auto">
            uv run uvicorn src.api.main:app --reload
          </pre>
          <button
            type="button"
            onClick={() => void loadBaseData()}
            className="inline-flex items-center gap-1.5 rounded-lg bg-teal-600 px-4 py-2 text-xs font-semibold text-white hover:bg-teal-700 cursor-pointer"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            <span>{t.retry}</span>
          </button>
        </div>
      </div>
    );
  }

  const activeMeter =
    regionDetail?.popometer ??
    (selectedRegion === "FI"
      ? meter.national
      : meter.regions.find((r) => r.region_code === selectedRegion) ?? meter.national);

  const displayedAlerts =
    selectedRegion === "FI"
      ? alerts?.alerts ?? []
      : regionDetail?.alerts ?? [];

  return (
    <div className="min-h-screen flex flex-col bg-slate-50">
      <Header
        lang={lang}
        onToggleLang={() => setLang((prev) => (prev === "en" ? "fi" : "en"))}
        selectedRegion={selectedRegion}
        onSelectRegion={setSelectedRegion}
        regions={meter.regions}
        asOfWeek={meter.as_of_week}
      />

      <main className="flex-1 mx-auto w-full max-w-6xl px-4 py-5 sm:px-6 space-y-5">
        {/* Compact Expandable "What is PöpöRadar?" */}
        <section className="rounded-xl border border-teal-200/80 bg-white shadow-xs overflow-hidden">
          <button
            type="button"
            onClick={() => setAboutOpen((prev) => !prev)}
            className="w-full px-4 py-2.5 flex items-center justify-between gap-2 text-left hover:bg-teal-50/40 transition cursor-pointer"
          >
            <span className="inline-flex items-center gap-2 text-xs font-semibold text-teal-900">
              <Info className="h-4 w-4 text-teal-600 shrink-0" />
              <span>{t.introTitle}</span>
            </span>
            {aboutOpen ? (
              <ChevronUp className="h-4 w-4 text-slate-500 shrink-0" />
            ) : (
              <ChevronDown className="h-4 w-4 text-slate-500 shrink-0" />
            )}
          </button>
          {aboutOpen && (
            <div className="px-4 pb-3.5 pt-1 border-t border-slate-100 text-xs sm:text-sm text-slate-600 space-y-1.5">
              <p className="leading-relaxed">{t.introBody}</p>
              <p className="text-xs font-semibold text-amber-800">{t.introDisclaimer}</p>
            </div>
          )}
        </section>

        {/*
          Responsive Content Grid:
          - Mobile order: PöpöMeter -> Early-Warning -> Active Viruses -> Map -> Calmest/Highest -> Trend Chart
          - Desktop order: [PöpöMeter + Early-Warning | Map] -> Active Viruses -> Calmest/Highest -> Trend Chart
        */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
          {/* 1. PöpöMeter + Early-Warning Radar */}
          <div className="order-1 lg:col-span-7 lg:order-1 flex flex-col gap-5">
            <PopoMeterCard
              meter={activeMeter}
              detail={regionDetail}
              lang={lang}
              onSelectFinland={() => setSelectedRegion("FI")}
            />

            <EarlyWarningBanner
              alerts={displayedAlerts}
              lang={lang}
              onSelectRegion={setSelectedRegion}
            />
          </div>

          {/* 2 on Mobile / 3 on Desktop: Active Viruses This Week */}
          {regionDetail && (
            <div className="order-2 lg:col-span-12 lg:order-3">
              <PathogenSnapshotGrid pathogens={regionDetail.top_pathogens} lang={lang} />
            </div>
          )}

          {/* 3 on Mobile / 2 on Desktop (Right Hero Column): Finland Map */}
          <div className="order-3 lg:col-span-5 lg:order-2">
            <FinlandMap
              regions={meter.regions}
              selectedRegion={selectedRegion}
              onSelectRegion={setSelectedRegion}
              lang={lang}
            />
          </div>

          {/* 4. Calmest Region / Highest Activity / Wastewater Monitored */}
          {highlights && (
            <div className="order-4 lg:col-span-12 lg:order-4 grid grid-cols-1 sm:grid-cols-3 gap-3">
              <button
                type="button"
                onClick={() => setSelectedRegion(highlights.calmest.region_code)}
                className="text-left rounded-2xl border border-emerald-200/80 bg-white p-4 shadow-xs hover:border-emerald-400 transition cursor-pointer"
              >
                <div className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wide text-emerald-700">
                  <ShieldCheck className="h-3.5 w-3.5" />
                  <span>{t.calmestRegion}</span>
                </div>
                <div className="mt-1.5 font-bold text-sm text-slate-900 truncate">
                  {formatRegionName(
                    highlights.calmest.region_code,
                    lang,
                    highlights.calmest.name_en,
                    highlights.calmest.name_fi,
                  )}
                </div>
                <div className="text-xs text-slate-500 mt-0.5">{highlights.calmest.score} / 100</div>
              </button>

              <button
                type="button"
                onClick={() => setSelectedRegion(highlights.highest.region_code)}
                className="text-left rounded-2xl border border-orange-200/80 bg-white p-4 shadow-xs hover:border-orange-400 transition cursor-pointer"
              >
                <div className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wide text-orange-700">
                  <Flame className="h-3.5 w-3.5" />
                  <span>{t.highestActivity}</span>
                </div>
                <div className="mt-1.5 font-bold text-sm text-slate-900 truncate">
                  {formatRegionName(
                    highlights.highest.region_code,
                    lang,
                    highlights.highest.name_en,
                    highlights.highest.name_fi,
                  )}
                </div>
                <div className="text-xs text-slate-500 mt-0.5">{highlights.highest.score} / 100</div>
              </button>

              <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
                <div className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wide text-teal-700">
                  <Waves className="h-3.5 w-3.5" />
                  <span>{t.wastewaterCoverage}</span>
                </div>
                <div className="mt-1.5 font-bold text-sm text-slate-900">
                  {highlights.wwCount} / {highlights.total} {t.regionsLabel}
                </div>
                <div className="text-xs text-slate-500 mt-0.5">THL sentinel plants</div>
              </div>
            </div>
          )}

          {/* 5. Wastewater vs. Confirmed Cases Trend Chart */}
          <div className="order-5 lg:col-span-12 lg:order-5">
            <PathogenTrendChart selectedRegion={selectedRegion} lang={lang} />
          </div>
        </div>

        <PipelineStatusBar health={health} lang={lang} />
      </main>

      <AttributionFooter
        attribution={meter.attribution}
        lang={lang}
        onOpenMath={() => setMathOpen(true)}
      />

      <MethodologyDrawer
        open={mathOpen}
        onClose={() => setMathOpen(false)}
        methodology={methodology}
        meter={activeMeter}
        lang={lang}
      />
    </div>
  );
}

export default App;
