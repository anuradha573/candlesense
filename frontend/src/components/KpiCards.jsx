import {
  DollarSign,
  TrendingUp,
  TrendingDown,
  BarChart2,
  Activity,
  Sparkles,
  Brain,
} from "lucide-react";
import { formatMoney, formatVolume } from "../services/api";

export default function KpiCards({ prediction, latestRow, prevRow, currencySymbol = "$" }) {
  if (!prediction && !latestRow) return null;

  const close = Number(latestRow?.Close ?? prediction?.latest_close);
  const prevClose = Number(prevRow?.Close);
  const dailyDiff =
    Number.isFinite(close) && Number.isFinite(prevClose) && prevClose > 0 ? close - prevClose : null;
  const dailyPct =
    dailyDiff !== null ? (dailyDiff / prevClose) * 100 : Number(latestRow?.Return) * 100;
  const isDailyUp = (dailyPct ?? 0) >= 0;

  const volume = Number(latestRow?.Volume);
  const volChange = Number(latestRow?.Volume_Change);
  const atr = Number(latestRow?.ATR_14);
  const vol20 = Number(latestRow?.Volatility_20);

  const latestPattern = latestRow?.Pattern ?? prediction?.latest_pattern ?? "None";
  const patternBias = latestRow?.Pattern_Bias ?? "None";
  const isBullishSignal = prediction?.predicted_direction?.includes("Bullish");
  const topProb = isBullishSignal
    ? prediction?.bullish_probability_pct
    : prediction?.bearish_probability_pct;

  return (
    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-6">
      <KpiCard
        title="Price"
        value={formatMoney(close, currencySymbol)}
        sub={`As of ${prediction?.as_of_date ?? latestRow?.Date ?? "—"}`}
        icon={DollarSign}
      />

      <KpiCard
        title="Daily Change"
        value={
          Number.isFinite(dailyPct)
            ? `${dailyPct >= 0 ? "+" : ""}${dailyPct.toFixed(2)}%`
            : "—"
        }
        sub={
          dailyDiff !== null
            ? `${dailyDiff >= 0 ? "+" : ""}${dailyDiff.toFixed(2)} vs prev close`
            : "Close-to-close"
        }
        valueClass={
          !Number.isFinite(dailyPct)
            ? "text-slate-100"
            : isDailyUp
              ? "text-[#10B981]"
              : "text-[#EF4444]"
        }
        icon={isDailyUp ? TrendingUp : TrendingDown}
        iconClass={isDailyUp ? "text-[#10B981]" : "text-[#EF4444]"}
      />

      <KpiCard
        title="Volume"
        value={formatVolume(volume)}
        sub={
          Number.isFinite(volChange)
            ? `${volChange >= 0 ? "+" : ""}${(volChange * 100).toFixed(1)}% vs prev day`
            : "Daily share volume"
        }
        icon={BarChart2}
      />

      <KpiCard
        title="ATR / Volatility"
        value={Number.isFinite(atr) ? formatMoney(atr, currencySymbol) : "—"}
        sub={
          Number.isFinite(vol20)
            ? `20d σ: ${(vol20 * 100).toFixed(2)}% daily`
            : "14d Average True Range"
        }
        icon={Activity}
        iconClass="text-amber-400"
      />

      <KpiCard
        title="Latest Pattern"
        value={latestPattern}
        sub={patternBias === "None" ? "No active signal" : `${patternBias} bias`}
        valueClass={
          patternBias === "Bullish"
            ? "text-[#6EE7B7]"
            : patternBias === "Bearish"
              ? "text-[#FCA5A5]"
              : "text-slate-200"
        }
        icon={Sparkles}
        iconClass="text-sky-400"
      />

      <KpiCard
        title="AI Signal"
        value={isBullishSignal ? "Bullish" : "Bearish"}
        sub={
          typeof topProb === "number"
            ? `${topProb.toFixed(1)}% probability`
            : prediction?.model ?? "ML Classifier"
        }
        valueClass={isBullishSignal ? "text-[#10B981]" : "text-[#EF4444]"}
        icon={Brain}
        iconClass={isBullishSignal ? "text-[#10B981]" : "text-[#EF4444]"}
      />
    </div>
  );
}

function KpiCard({
  title,
  value,
  sub,
  icon,
  valueClass = "text-slate-100",
  iconClass = "text-slate-400",
}) {
  const Icon = icon;
  return (
    <div className="rounded-xl border border-[#1F2937] bg-[#111827] p-4 transition-colors hover:border-[#374151]">
      <div className="mb-2 flex items-center justify-between text-xs font-medium text-slate-400">
        <span>{title}</span>
        <Icon className={`h-4 w-4 ${iconClass}`} />
      </div>
      <div className={`font-mono text-lg font-bold tracking-tight tabular-nums ${valueClass} truncate`}>
        {value}
      </div>
      <div className="mt-1 text-[11px] text-slate-500 truncate">{sub}</div>
    </div>
  );
}
