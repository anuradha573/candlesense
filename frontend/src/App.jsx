import { useEffect, useState } from "react";
import { AlertCircle, Loader2 } from "lucide-react";
import Sidebar from "./components/Sidebar";
import { NAV_ITEMS } from "./services/navigation";
import TopBar from "./components/TopBar";
import OverviewPage from "./pages/OverviewPage";
import { API_BASE, fetchDashboardData, getCurrencySymbol } from "./services/api";

export default function App() {
  const [activePage, setActivePage] = useState("overview");
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [ticker, setTicker] = useState("AAPL");
  const [refreshKey, setRefreshKey] = useState(0);

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const controller = new AbortController();
    let cancelled = false;

    const load = async () => {
      setLoading(true);
      setError(null);
      try {
        const result = await fetchDashboardData(ticker, controller.signal, refreshKey > 0);
        if (cancelled) return;
        setData(result);
      } catch (err) {
        if (cancelled || err?.name === "AbortError") return;
        setData(null);
        const message =
          err instanceof TypeError
            ? `Could not connect to FastAPI backend at ${API_BASE}`
            : err?.message || `Failed to load analytics for ${ticker}.`;
        setError(message);
      } finally {
        if (!cancelled) setLoading(false);
      }
    };

    load();
    return () => {
      cancelled = true;
      controller.abort();
    };
  }, [ticker, refreshKey]);

  const handleSelectTicker = (nextTicker) => {
    const normalized = nextTicker.trim().toUpperCase();
    if (!normalized) return;
    if (normalized === ticker) {
      setRefreshKey((k) => k + 1);
    } else {
      setTicker(normalized);
    }
  };

  const activeNav = NAV_ITEMS.find((item) => item.id === activePage) || NAV_ITEMS[0];
  const displayTicker = data?.prediction?.ticker || ticker;
  const currencySymbol = getCurrencySymbol(displayTicker);

  return (
    <div className="min-h-screen bg-[#0B0F19] text-slate-100">
      <Sidebar
        activePage={activePage}
        onSelectPage={setActivePage}
        mobileOpen={mobileMenuOpen}
        onCloseMobile={() => setMobileMenuOpen(false)}
      />

      <div className="lg:pl-60">
        <TopBar
          pageTitle={activeNav.label}
          activeTicker={ticker}
          onSelectTicker={handleSelectTicker}
          onRefresh={() => setRefreshKey((k) => k + 1)}
          onOpenMobileMenu={() => setMobileMenuOpen(true)}
          loading={loading}
        />

        <main className="mx-auto max-w-[1600px] p-4 sm:p-6">
          {error && (
            <div className="mb-5 flex items-start gap-2.5 rounded-xl border border-[#EF4444]/60 bg-[#450A0A]/80 p-4 text-sm text-[#FCA5A5]">
              <AlertCircle className="mt-0.5 h-4.5 w-4.5 shrink-0" />
              <div>
                <div className="font-semibold">Unable to load market data</div>
                <div className="mt-0.5 text-xs text-red-200/90">{error}</div>
              </div>
            </div>
          )}

          {loading ? (
            <div className="flex min-h-[340px] flex-col items-center justify-center gap-3 rounded-xl border border-[#1F2937] bg-[#111827] p-8 text-slate-400">
              <Loader2 className="h-7 w-7 animate-spin text-[#10B981]" />
              <div className="text-sm font-medium text-slate-200">
                Loading {ticker} analytics...
              </div>
              <div className="text-xs text-slate-500">
                Fetching OHLCV, detecting 10 candlestick patterns, computing 17 features, and evaluating models
              </div>
            </div>
          ) : data ? (
            <OverviewPage
              activePage={activePage}
              displayTicker={displayTicker}
              currencySymbol={currencySymbol}
              prediction={data.prediction}
              patternsResp={data.patterns}
              marketData={data.marketData}
              modelPerf={data.modelPerf}
            />
          ) : !error ? (
            <div className="flex min-h-[260px] items-center justify-center rounded-xl border border-[#1F2937] bg-[#111827] p-8 text-sm text-slate-500">
              Select a ticker above to load market analytics.
            </div>
          ) : null}
        </main>
      </div>
    </div>
  );
}
