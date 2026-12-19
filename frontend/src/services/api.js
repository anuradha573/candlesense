export const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

export const PRESET_TICKERS = ["AAPL", "MSFT", "RELIANCE.NS", "TCS.NS"];

export function getCurrencySymbol(ticker) {
  if (!ticker) return "$";
  const upper = ticker.toUpperCase();
  if (upper.endsWith(".NS") || upper.endsWith(".BO")) return "₹";
  return "$";
}

export function formatMoney(value, currencySymbol = "$", digits = 2) {
  const num = Number(value);
  return Number.isFinite(num) ? `${currencySymbol}${num.toFixed(digits)}` : "—";
}

export function formatVolume(value) {
  const num = Number(value);
  if (!Number.isFinite(num)) return "—";
  if (num >= 1_000_000_000) return `${(num / 1_000_000_000).toFixed(2)}B`;
  if (num >= 1_000_000) return `${(num / 1_000_000).toFixed(2)}M`;
  if (num >= 1_000) return `${(num / 1_000).toFixed(1)}K`;
  return String(num);
}

async function fetchJson(url, signal) {
  const res = await fetch(url, { signal });
  if (!res.ok) {
    let detail = `Backend API returned HTTP ${res.status}.`;
    try {
      const body = await res.json();
      if (body?.detail) detail = body.detail;
    } catch {
      // Preserve default error message
    }
    throw new Error(detail);
  }
  return res.json();
}

export async function fetchDashboardData(ticker, signal, refresh = false) {
  const q = encodeURIComponent(ticker);
  const r = refresh ? "&refresh=true" : "";
  const [prediction, patternsResp, marketResp, modelPerf] = await Promise.all([
    fetchJson(`${API_BASE}/api/predict?ticker=${q}${r}`, signal),
    fetchJson(`${API_BASE}/api/patterns?ticker=${q}&limit=20${r}`, signal),
    fetchJson(`${API_BASE}/api/market-data?ticker=${q}&limit=100${r}`, signal),
    fetchJson(`${API_BASE}/api/model-performance?ticker=${q}${r}`, signal),
  ]);

  return {
    prediction,
    patterns: patternsResp,
    marketData: marketResp?.data || [],
    modelPerf,
  };
}
