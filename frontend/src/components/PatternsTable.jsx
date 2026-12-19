import { useState } from "react";
import { Layers } from "lucide-react";
import { formatMoney, formatVolume } from "../services/api";

function getBiasClasses(bias) {
  if (bias === "Bullish") return "bg-[#064E3B] text-[#6EE7B7] border-[#10B981]/30";
  if (bias === "Bearish") return "bg-[#450A0A] text-[#FCA5A5] border-[#EF4444]/30";
  if (bias === "Neutral") return "bg-slate-800 text-slate-300 border-slate-600";
  return "bg-[#1F2937] text-slate-400 border-[#374151]";
}

export default function PatternsTable({ patternsResp, currencySymbol = "$" }) {
  const [onlyDetected, setOnlyDetected] = useState(false);

  const rows = patternsResp?.data || [];
  const summary = patternsResp?.summary || [];
  const totalDetected = patternsResp?.total_detected ?? 0;
  const totalBars = patternsResp?.total_bars ?? 0;

  const visibleRows = onlyDetected ? rows.filter((r) => r.Pattern !== "None") : rows;

  return (
    <section className="rounded-xl border border-[#1F2937] bg-[#111827] p-5">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <Layers className="h-4.5 w-4.5 text-[#10B981]" />
          <div>
            <h2 className="text-sm font-semibold text-slate-100">
              Candlestick Patterns & Summary
            </h2>
            <p className="text-xs text-slate-500">
              {totalDetected} patterns detected across {totalBars} historical bars
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={() => setOnlyDetected((prev) => !prev)}
          aria-pressed={onlyDetected}
          className={`cursor-pointer rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors ${
            onlyDetected
              ? "border-[#10B981] bg-[#064E3B] text-[#6EE7B7]"
              : "border-[#374151] bg-[#0B0F19] text-slate-300 hover:text-white"
          }`}
        >
          {onlyDetected ? "Showing Detected Only" : "Filter: Detected Only"}
        </button>
      </div>

      {/* Summary Chips */}
      {summary.length > 0 ? (
        <div className="mb-4 flex flex-wrap gap-2">
          {summary.map((item) => (
            <div
              key={item.pattern}
              className={`inline-flex items-center gap-2 rounded-lg border px-2.5 py-1 text-xs font-medium ${getBiasClasses(
                item.bias
              )}`}
            >
              <span>{item.pattern}</span>
              <span className="rounded bg-black/25 px-1.5 py-0.5 font-mono text-[11px] tabular-nums">
                {item.count}
              </span>
            </div>
          ))}
        </div>
      ) : (
        <div className="mb-4 rounded-lg border border-[#1F2937] bg-[#0B0F19] p-3 text-xs text-slate-500">
          No classic candlestick patterns detected in the cached window.
        </div>
      )}

      {/* Patterns Table */}
      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-left text-xs sm:text-sm">
          <thead>
            <tr className="border-b border-[#1F2937] text-slate-400">
              <th className="px-2.5 py-2.5 font-medium">Date</th>
              <th className="px-2.5 py-2.5 font-medium">Open</th>
              <th className="px-2.5 py-2.5 font-medium">High</th>
              <th className="px-2.5 py-2.5 font-medium">Low</th>
              <th className="px-2.5 py-2.5 font-medium">Close</th>
              <th className="px-2.5 py-2.5 font-medium">Volume</th>
              <th className="px-2.5 py-2.5 font-medium">RSI (14)</th>
              <th className="px-2.5 py-2.5 font-medium">Pattern</th>
              <th className="px-2.5 py-2.5 font-medium">Bias</th>
            </tr>
          </thead>
          <tbody>
            {visibleRows.length === 0 ? (
              <tr>
                <td colSpan={9} className="px-3 py-6 text-center text-xs text-slate-500">
                  No rows match the current filter.
                </td>
              </tr>
            ) : (
              visibleRows.map((row) => {
                const isUp = Number(row.Close) >= Number(row.Open);
                return (
                  <tr
                    key={row.Date}
                    className="border-b border-[#1F2937]/80 hover:bg-[#0B0F19]/60"
                  >
                    <td className="px-2.5 py-2.5 font-mono text-slate-300 tabular-nums">
                      {row.Date}
                    </td>
                    <td className="px-2.5 py-2.5 font-mono text-slate-200 tabular-nums">
                      {formatMoney(row.Open, currencySymbol)}
                    </td>
                    <td className="px-2.5 py-2.5 font-mono text-slate-200 tabular-nums">
                      {formatMoney(row.High, currencySymbol)}
                    </td>
                    <td className="px-2.5 py-2.5 font-mono text-slate-200 tabular-nums">
                      {formatMoney(row.Low, currencySymbol)}
                    </td>
                    <td
                      className={`px-2.5 py-2.5 font-mono font-semibold tabular-nums ${
                        isUp ? "text-[#10B981]" : "text-[#EF4444]"
                      }`}
                    >
                      {formatMoney(row.Close, currencySymbol)}
                    </td>
                    <td className="px-2.5 py-2.5 font-mono text-slate-400 tabular-nums">
                      {formatVolume(row.Volume)}
                    </td>
                    <td className="px-2.5 py-2.5 font-mono text-slate-300 tabular-nums">
                      {Number.isFinite(Number(row.RSI_14))
                        ? Number(row.RSI_14).toFixed(1)
                        : "—"}
                    </td>
                    <td className="px-2.5 py-2.5">
                      <span
                        className={`inline-block rounded-md border px-2 py-0.5 text-[11px] font-medium ${getBiasClasses(
                          row.Pattern === "None" ? "None" : row.Pattern_Bias
                        )}`}
                      >
                        {row.Pattern}
                      </span>
                    </td>
                    <td className="px-2.5 py-2.5 text-xs text-slate-400">
                      {row.Pattern_Bias || "—"}
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
