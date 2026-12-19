import { useState } from "react";
import { Search } from "lucide-react";
import { PRESET_TICKERS } from "../services/api";

export default function TickerSelector({ activeTicker, onSelectTicker, disabled = false }) {
  const [inputValue, setInputValue] = useState("");

  const handleSubmit = (e) => {
    e.preventDefault();
    const cleaned = inputValue.trim().toUpperCase();
    if (!cleaned) return;
    onSelectTicker(cleaned);
    setInputValue("");
  };

  return (
    <div className="flex flex-wrap items-center gap-2">
      <div className="flex flex-wrap items-center gap-1.5">
        {PRESET_TICKERS.map((symbol) => {
          const isActive = symbol === activeTicker;
          return (
            <button
              key={symbol}
              type="button"
              onClick={() => onSelectTicker(symbol)}
              disabled={disabled && isActive}
              aria-pressed={isActive}
              className={`rounded-lg border px-2.5 py-1.5 text-xs font-semibold transition-colors cursor-pointer ${
                isActive
                  ? "border-[#10B981] bg-[#064E3B] text-[#6EE7B7]"
                  : "border-[#374151] bg-[#111827] text-slate-300 hover:border-slate-500 hover:text-white"
              }`}
            >
              {symbol}
            </button>
          );
        })}
      </div>

      <form onSubmit={handleSubmit} className="flex items-center gap-1.5">
        <div className="relative flex items-center">
          <Search className="pointer-events-none absolute left-2.5 h-3.5 w-3.5 text-slate-500" />
          <input
            type="text"
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            placeholder="Custom ticker (e.g. NVDA)"
            aria-label="Custom stock ticker symbol"
            maxLength={20}
            className="w-44 rounded-lg border border-[#374151] bg-[#111827] py-1.5 pr-2.5 pl-8 text-xs text-slate-100 placeholder-slate-500 outline-none focus:border-[#10B981]"
          />
        </div>
        <button
          type="submit"
          disabled={!inputValue.trim()}
          className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors ${
            inputValue.trim()
              ? "cursor-pointer bg-[#10B981] text-[#052E16] hover:bg-[#34D399]"
              : "cursor-not-allowed bg-[#1F2937] text-slate-500"
          }`}
        >
          Load
        </button>
      </form>
    </div>
  );
}
