import { Menu, RefreshCw } from "lucide-react";
import TickerSelector from "./TickerSelector";

export default function TopBar({
  pageTitle,
  activeTicker,
  onSelectTicker,
  onRefresh,
  onOpenMobileMenu,
  loading,
}) {
  return (
    <header className="sticky top-0 z-20 flex flex-wrap items-center justify-between gap-3 border-b border-[#1F2937] bg-[#0B0F19]/95 px-4 py-3 backdrop-blur-sm sm:px-6">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onOpenMobileMenu}
          aria-label="Open navigation menu"
          className="rounded-lg border border-[#1F2937] bg-[#111827] p-2 text-slate-300 hover:text-white lg:hidden"
        >
          <Menu className="h-4 w-4" />
        </button>
        <div>
          <h1 className="text-base font-bold tracking-tight text-slate-100 sm:text-lg">
            {pageTitle}
          </h1>
          <p className="text-xs text-slate-500">
            Active Ticker:{" "}
            <span className="font-mono font-semibold text-[#10B981]">{activeTicker}</span>
          </p>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-2.5">
        <TickerSelector
          activeTicker={activeTicker}
          onSelectTicker={onSelectTicker}
          disabled={loading}
        />
        <button
          type="button"
          onClick={onRefresh}
          disabled={loading}
          className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-[#374151] bg-[#111827] px-3 py-1.5 text-xs font-medium text-slate-200 transition-colors hover:border-slate-500 hover:text-white disabled:opacity-60"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
          <span>Refresh</span>
        </button>
      </div>
    </header>
  );
}
