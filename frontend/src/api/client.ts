import type {
  AlertsResponse,
  HealthResponse,
  MeterResponse,
  MethodologyResponse,
  PathogenTrendsResponse,
  RegionDetailResponse,
} from "./types";

const defaultBase = import.meta.env.DEV ? "http://localhost:8000" : "";
export const API_BASE_URL = (import.meta.env.VITE_API_URL ?? defaultBase).replace(/\/+$/, "");

async function fetchJson<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${path}`);
  if (!res.ok) {
    throw new Error(`API ${path} failed with HTTP ${res.status}`);
  }
  return (await res.json()) as T;
}

export const apiClient = {
  getHealth: () => fetchJson<HealthResponse>("/api/v1/health"),
  getMeter: () => fetchJson<MeterResponse>("/api/v1/meter"),
  getRegionDetail: (regionCode: string) =>
    fetchJson<RegionDetailResponse>(`/api/v1/regions/${encodeURIComponent(regionCode)}`),
  getAlerts: (regionCode?: string) => {
    const query = regionCode ? `?region=${encodeURIComponent(regionCode)}` : "";
    return fetchJson<AlertsResponse>(`/api/v1/alerts${query}`);
  },
  getMethodology: () => fetchJson<MethodologyResponse>("/api/v1/methodology"),
  getPathogenTrends: (pathogenCode: string, regionCode = "FI", weeks = 12) =>
    fetchJson<PathogenTrendsResponse>(
      `/api/v1/pathogens/${encodeURIComponent(pathogenCode)}/trends?region=${encodeURIComponent(
        regionCode,
      )}&weeks=${weeks}`,
    ),
};
