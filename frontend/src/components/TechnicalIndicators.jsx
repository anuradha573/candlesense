import { Gauge } from "lucide-react";
import { formatMoney } from "../services/api";

function toNum(value) {
  const n = Number(value);
  return Number.isFinite(n) ? n : null;
}

function getRsiStatus(rsi) {
  if (rsi === null) return { label: "—", cls: "bg-[#1F2937] text-slate-400" };
  if (rsi >= 70) return { label: "Overbought", cls: "bg-[#450A0A] text-[#FCA5A5]" };
  if (rsi <= 30) return { label: "Oversold", cls: "bg-[#064E3B] text-[#6EE7B7]" };
  return { label: "Neutral", cls: "bg-slate-800 text-slate-300" };
}

function getBollingerStatus(close, upper, lower) {
  if (close === null || upper === null || lower === null || upper === lower) {
    return { label: "—", pct: 50, cls: "bg-[#1F2937] text-slate-400" };
  }
  const rawPct = ((close - lower) / (upper - lower)) * 100;
  const clamped = Math.max(0, Math.min(100, rawPct));
  if (close >= upper) return { label: "Above Upper", pct: 100, cls: "bg-[#450A0A] text-[#FCA5A5]" };
  if (close <= lower) return { label: "Below Lower", pct: 0, cls: "bg-[#064E3B] text-[#6EE7B7]" };
  if (clamped >= 75) return { label: "Near Upper", pct: clamped, cls: "bg-amber-950 text-amber-300" };
  if (clamped <= 25) return { label: "Near Lower", pct: clamped, cls: "bg-sky-950 text-sky-300" };
  return { label: "Mid-Band", pct: clamped, cls: "bg-slate-800 text-slate-300" };
}

export default function TechnicalIndicators({ latestRow, currencySymbol = "$" }) {
  if (!latestRow) return null;

  const close = toNum(latestRow.Close);
  const rsi = toNum(latestRow.RSI_14);
  const macd = toNum(latestRow.MACD);
  const macdSignal = toNum(latestRow.MACD_Signal);
  const macdHist = macd !== null && macdSignal !== null ? macd - macdSignal : null;
  const bbUpper = toNum(latestRow.BB_Upper);
  const bbMid = toNum(latestRow.BB_Middle);
  const bbLower = toNum(latestRow.BB_Lower);
  const atr = toNum(latestRow.ATR_14);
  const vol20 = toNum(latestRow.Volatility_20);
  const ocPct = toNum(latestRow.Open_Close_Pct);
  const volChange = toNum(latestRow.Volume_Change);

  const rsiStatus = getRsiStatus(rsi);
  const bbStatus = getBollingerStatus(close, bbUpper, bbLower);
  const macdBullish = macdHist !== null && macdHist >= 0;
  const atrPct = atr !== null && close !== null && close > 0 ? (atr / close) * 100 : null;

  const fmtSigned = (val) => (val !== null ? `${val >= 0 ? "+" : ""}${val.toFixed(2)}` : "—");

  return (
    <section className="rounded-xl border border-[#1F2937] bg-[#111827] p-5">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Gauge className="h-4.5 w-4.5 text-sky-400" />
          <h2 className="text-sm font-semibold text-slate-100">Technical Indicators</h2>
        </div>
        <span className="font-mono text-xs text-slate-500">Latest bar: {latestRow.Date}</span>
      </div>

      <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2 xl:grid-cols-4">
        <IndicatorCard title="RSI (14)" badge={rsiStatus.label} badgeClass={rsiStatus.cls}>
          <div className="mb-2.5 font-mono text-2xl font-bold text-slate-100 tabular-nums">
            {rsi !== null ? rsi.toFixed(1) : "—"}
          </div>
          <div className="relative h-2 rounded-full bg-[#1F2937]">
            <div
              className={`h-full rounded-full ${
                rsi !== null && rsi >= 70
                  ? "bg-[#EF4444]"
                  : rsi !== null && rsi <= 30
                    ? "bg-[#10B981]"
                    : "bg-sky-400"
              }`}
              style={{ width: `${rsi !== null ? Math.max(0, Math.min(100, rsi)) : 0}%` }}
            />
            <span className="absolute -top-0.5 left-[30%] h-3 w-px bg-slate-500" />
            <span className="absolute -top-0.5 left-[70%] h-3 w-px bg-slate-500" />
          </div>
          <div className="mt-1.5 flex justify-between font-mono text-[10px] text-slate-500">
            <span>0</span><span>30</span><span>70</span><span>100</span>
          </div>
        </IndicatorCard>

        <IndicatorCard
          title="MACD (12, 26, 9)"
          badge={macdHist === null ? "—" : macdBullish ? "Bullish" : "Bearish"}
          badgeClass={
            macdHist === null
              ? "bg-[#1F2937] text-slate-400"
              : macdBullish
                ? "bg-[#064E3B] text-[#6EE7B7]"
                : "bg-[#450A0A] text-[#FCA5A5]"
          }
        >
          <div
            className={`mb-2 font-mono text-2xl font-bold tabular-nums ${
              macd === null ? "text-slate-100" : macd >= 0 ? "text-[#10B981]" : "text-[#EF4444]"
            }`}
          >
            {fmtSigned(macd)}
          </div>
          <MetricRow label="Signal (9)" value={fmtSigned(macdSignal)} />
          <MetricRow
            label="Histogram"
            value={fmtSigned(macdHist)}
            valueClass={macdHist === null ? "text-slate-200" : macdBullish ? "text-[#10B981]" : "text-[#EF4444]"}
          />
        </IndicatorCard>

        <IndicatorCard
          title="Bollinger Bands (20, 2)"
          badge={bbStatus.label}
          badgeClass={bbStatus.cls}
        >
          <div className="mb-2.5 space-y-0.5">
            <MetricRow label="Upper" value={formatMoney(bbUpper, currencySymbol)} valueClass="text-[#FCA5A5]" />
            <MetricRow label="Middle (SMA 20)" value={formatMoney(bbMid, currencySymbol)} />
            <MetricRow label="Lower" value={formatMoney(bbLower, currencySymbol)} valueClass="text-[#6EE7B7]" />
          </div>
          <div className="relative h-2 rounded-full bg-[#1F2937]">
            <div
              className="absolute -top-[3px] h-3.5 w-2.5 rounded border border-[#0B0F19] bg-sky-400"
              style={{ left: `calc(${bbStatus.pct}% - 5px)` }}
            />
          </div>
          <div className="mt-1.5 flex justify-between font-mono text-[10px] text-slate-500">
            <span>Lower</span>
            <span>{formatMoney(close, currencySymbol)}</span>
            <span>Upper</span>
          </div>
        </IndicatorCard>

        <IndicatorCard
          title="ATR (14) & Volatility"
          badge={atrPct !== null ? `${atrPct.toFixed(2)}% of close` : "—"}
          badgeClass="bg-slate-800 text-slate-300"
        >
          <div className="mb-2 font-mono text-2xl font-bold text-slate-100 tabular-nums">
            {formatMoney(atr, currencySymbol)}
          </div>
          <MetricRow
            label="20d Daily Vol (σ)"
            value={vol20 !== null ? `${(vol20 * 100).toFixed(2)}%` : "—"}
            valueClass="text-amber-300"
          />
          <MetricRow
            label="Open-Close % / Vol Δ"
            value={`${ocPct !== null ? `${ocPct >= 0 ? "+" : ""}${(ocPct * 100).toFixed(2)}%` : "—"} / ${
              volChange !== null ? `${volChange >= 0 ? "+" : ""}${(volChange * 100).toFixed(0)}%` : "—"
            }`}
          />
        </IndicatorCard>
      </div>
    </section>
  );
}

function IndicatorCard({ title, badge, badgeClass, children }) {
  return (
    <div className="rounded-xl border border-[#1F2937] bg-[#0B0F19] p-4">
      <div className="mb-2.5 flex items-center justify-between gap-2">
        <span className="text-xs font-medium text-slate-400">{title}</span>
        <span className={`whitespace-nowrap rounded-md px-2 py-0.5 text-[10px] font-medium ${badgeClass}`}>
          {badge}
        </span>
      </div>
      {children}
    </div>
  );
}

function MetricRow({ label, value, valueClass = "text-slate-200" }) {
  return (
    <div className="flex items-center justify-between gap-2 text-xs">
      <span className="text-slate-500">{label}</span>
      <span className={`font-mono font-semibold tabular-nums ${valueClass}`}>{value}</span>
    </div>
  );
}
