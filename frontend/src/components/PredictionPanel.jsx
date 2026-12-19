import { Activity, Clock, TrendingDown, TrendingUp } from "lucide-react";

export default function PredictionPanel({ prediction }) {
  if (!prediction) return null;

  const isBullish = prediction.predicted_direction?.includes("Bullish");
  const bullishPct = Number(prediction.bullish_probability_pct ?? 0);
  const bearishPct = Number(prediction.bearish_probability_pct ?? 0);
  const formattedTs = prediction.timestamp
    ? new Date(prediction.timestamp).toLocaleString()
    : prediction.as_of_date;

  return (
    <section className="flex h-full flex-col justify-between rounded-xl border border-[#1F2937] bg-[#111827] p-5">
      <div>
        <div className="mb-4 flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Activity className="h-4.5 w-4.5 text-[#10B981]" />
            <h2 className="text-sm font-semibold text-slate-100">AI Next-Day Prediction</h2>
          </div>
          <span className="rounded-md border border-[#1F2937] bg-[#0B0F19] px-2 py-0.5 font-mono text-[10px] text-slate-400">
            {prediction.ticker}
          </span>
        </div>

        {/* Direction Badge */}
        <div
          className={`mb-5 flex items-center justify-between rounded-xl border p-4 ${
            isBullish
              ? "border-[#10B981]/35 bg-[#064E3B]/35"
              : "border-[#EF4444]/35 bg-[#450A0A]/35"
          }`}
        >
          <div>
            <div className="text-[11px] uppercase tracking-wider text-slate-400">
              Predicted Direction
            </div>
            <div
              className={`mt-1 text-xl font-bold tracking-tight ${
                isBullish ? "text-[#10B981]" : "text-[#EF4444]"
              }`}
            >
              {prediction.predicted_direction}
            </div>
            <div className="mt-1 text-xs text-slate-400">
              Latest pattern:{" "}
              <span className="font-medium text-slate-200">{prediction.latest_pattern}</span>
            </div>
          </div>
          <div
            className={`flex h-11 w-11 items-center justify-center rounded-full border ${
              isBullish
                ? "border-[#10B981]/40 bg-[#10B981]/15 text-[#10B981]"
                : "border-[#EF4444]/40 bg-[#EF4444]/15 text-[#EF4444]"
            }`}
          >
            {isBullish ? (
              <TrendingUp className="h-5 w-5" />
            ) : (
              <TrendingDown className="h-5 w-5" />
            )}
          </div>
        </div>

        {/* Probability Bars */}
        <div className="space-y-3.5">
          <ProbBar label="Bullish (UP)" pct={bullishPct} barClass="bg-[#10B981]" textClass="text-[#6EE7B7]" />
          <ProbBar label="Bearish (DOWN/FLAT)" pct={bearishPct} barClass="bg-[#EF4444]" textClass="text-[#FCA5A5]" />
        </div>
      </div>

      {/* Model Metadata & Disclaimer */}
      <div className="mt-5 space-y-2 border-t border-[#1F2937] pt-4 text-xs text-slate-400">
        <div className="flex items-center justify-between gap-2">
          <span className="text-slate-500">Model</span>
          <span className="truncate font-mono text-[11px] text-slate-200">{prediction.model}</span>
        </div>
        <div className="flex items-center justify-between gap-2">
          <span className="inline-flex items-center gap-1 text-slate-500">
            <Clock className="h-3 w-3" /> Updated
          </span>
          <span className="font-mono text-[11px] text-slate-400 tabular-nums">{formattedTs}</span>
        </div>
        <p className="rounded-lg bg-[#0B0F19] p-2.5 text-[11px] leading-relaxed text-slate-500">
          {prediction.note}
        </p>
      </div>
    </section>
  );
}

function ProbBar({ label, pct, barClass, textClass }) {
  const clamped = Math.max(0, Math.min(100, pct));
  return (
    <div>
      <div className="mb-1.5 flex items-center justify-between text-xs">
        <span className="text-slate-300">{label}</span>
        <span className={`font-mono font-semibold tabular-nums ${textClass}`}>
          {pct.toFixed(2)}%
        </span>
      </div>
      <div className="h-2.5 w-full overflow-hidden rounded-full bg-[#1F2937]">
        <div
          className={`h-full rounded-full transition-all duration-300 ${barClass}`}
          style={{ width: `${clamped}%` }}
        />
      </div>
    </div>
  );
}
