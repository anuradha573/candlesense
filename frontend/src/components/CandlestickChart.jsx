import { useEffect, useMemo, useRef, useState } from "react";
import {
  CandlestickSeries,
  ColorType,
  CrosshairMode,
  HistogramSeries,
  LineSeries,
  createChart,
  createSeriesMarkers,
} from "lightweight-charts";
import { CandlestickChart as CandlestickIcon } from "lucide-react";
import { formatMoney, formatVolume } from "../services/api";

const BULL_COLOR = "#10B981";
const BEAR_COLOR = "#EF4444";
const SMA_COLOR = "#F59E0B";
const EMA_COLOR = "#38BDF8";
const BG_COLOR = "#111827";
const GRID_COLOR = "#1F2937";
const TEXT_COLOR = "#94A3B8";

const PATTERN_META = {
  "Bullish Engulfing": { short: "BE", position: "belowBar", shape: "arrowUp", color: BULL_COLOR, badgeBg: "#064E3B", badgeText: "#6EE7B7" },
  Hammer: { short: "H", position: "belowBar", shape: "arrowUp", color: BULL_COLOR, badgeBg: "#064E3B", badgeText: "#6EE7B7" },
  "Inverted Hammer": { short: "IH", position: "belowBar", shape: "arrowUp", color: BULL_COLOR, badgeBg: "#064E3B", badgeText: "#6EE7B7" },
  "Morning Star": { short: "MS", position: "belowBar", shape: "arrowUp", color: BULL_COLOR, badgeBg: "#064E3B", badgeText: "#6EE7B7" },
  "Three White Soldiers": { short: "3WS", position: "belowBar", shape: "arrowUp", color: BULL_COLOR, badgeBg: "#064E3B", badgeText: "#6EE7B7" },
  "Bearish Engulfing": { short: "BrE", position: "aboveBar", shape: "arrowDown", color: BEAR_COLOR, badgeBg: "#450A0A", badgeText: "#FCA5A5" },
  "Shooting Star": { short: "SS", position: "aboveBar", shape: "arrowDown", color: BEAR_COLOR, badgeBg: "#450A0A", badgeText: "#FCA5A5" },
  "Evening Star": { short: "ES", position: "aboveBar", shape: "arrowDown", color: BEAR_COLOR, badgeBg: "#450A0A", badgeText: "#FCA5A5" },
  "Three Black Crows": { short: "3BC", position: "aboveBar", shape: "arrowDown", color: BEAR_COLOR, badgeBg: "#450A0A", badgeText: "#FCA5A5" },
  Doji: { short: "D", position: "aboveBar", shape: "circle", color: "#94A3B8", badgeBg: "#1E293B", badgeText: "#CBD5E1" },
};

function formatTimeKey(time) {
  if (!time) return null;
  if (typeof time === "string") return time;
  if (typeof time === "object" && "year" in time) {
    return `${time.year}-${String(time.month).padStart(2, "0")}-${String(time.day).padStart(2, "0")}`;
  }
  return null;
}

export default function CandlestickChart({
  data = [],
  ticker = "AAPL",
  currencySymbol = "$",
  height = 400,
}) {
  const chartContainerRef = useRef(null);
  const smaSeriesRef = useRef(null);
  const emaSeriesRef = useRef(null);

  const [showSMA, setShowSMA] = useState(true);
  const [showEMA, setShowEMA] = useState(true);
  const [tooltip, setTooltip] = useState(null);

  const showSMARef = useRef(showSMA);
  const showEMARef = useRef(showEMA);

  useEffect(() => {
    showSMARef.current = showSMA;
    smaSeriesRef.current?.applyOptions({ visible: showSMA });
  }, [showSMA]);

  useEffect(() => {
    showEMARef.current = showEMA;
    emaSeriesRef.current?.applyOptions({ visible: showEMA });
  }, [showEMA]);

  const seriesData = useMemo(() => {
    const sorted = [...data]
      .filter((row) => row && row.Date)
      .sort((a, b) => String(a.Date).localeCompare(String(b.Date)));

    const rowMap = new Map();
    const candles = [];
    const volume = [];
    const sma = [];
    const ema = [];
    const markers = [];

    for (const row of sorted) {
      const time = String(row.Date);
      if (rowMap.has(time)) continue;

      const open = Number(row.Open);
      const high = Number(row.High);
      const low = Number(row.Low);
      const close = Number(row.Close);
      const vol = Number(row.Volume);
      const smaVal = Number(row.SMA_10);
      const emaVal = Number(row.EMA_10);
      const pattern = row.Pattern || "None";

      if (![open, high, low, close].every(Number.isFinite)) continue;

      const isUp = close >= open;
      rowMap.set(time, {
        ...row,
        Date: time,
        Open: open,
        High: high,
        Low: low,
        Close: close,
        Volume: vol,
        SMA_10: smaVal,
        EMA_10: emaVal,
        Pattern: pattern,
      });

      candles.push({ time, open, high, low, close });

      if (Number.isFinite(vol)) {
        volume.push({
          time,
          value: vol,
          color: isUp ? "rgba(16, 185, 129, 0.32)" : "rgba(239, 68, 68, 0.32)",
        });
      }
      if (Number.isFinite(smaVal)) sma.push({ time, value: smaVal });
      if (Number.isFinite(emaVal)) ema.push({ time, value: emaVal });

      const meta = PATTERN_META[pattern];
      if (meta) {
        markers.push({
          time,
          position: meta.position,
          shape: meta.shape,
          color: meta.color,
          text: meta.short,
        });
      }
    }

    return { rowMap, candles, volume, sma, ema, markers };
  }, [data]);

  useEffect(() => {
    const container = chartContainerRef.current;
    if (!container || seriesData.candles.length === 0) return;

    const chart = createChart(container, {
      width: container.clientWidth || 720,
      height,
      layout: {
        background: { type: ColorType.Solid, color: BG_COLOR },
        textColor: TEXT_COLOR,
        fontFamily: "Inter, system-ui, sans-serif",
      },
      grid: {
        vertLines: { color: GRID_COLOR },
        horzLines: { color: GRID_COLOR },
      },
      crosshair: {
        mode: CrosshairMode.Normal,
        vertLine: { color: "#475569", width: 1, labelBackgroundColor: "#1F2937" },
        horzLine: { color: "#475569", width: 1, labelBackgroundColor: "#1F2937" },
      },
      rightPriceScale: {
        borderColor: GRID_COLOR,
        scaleMargins: { top: 0.1, bottom: 0.25 },
      },
      timeScale: {
        borderColor: GRID_COLOR,
        timeVisible: false,
        rightOffset: 4,
      },
    });

    const candleSeries = chart.addSeries(CandlestickSeries, {
      upColor: BULL_COLOR,
      downColor: BEAR_COLOR,
      borderUpColor: BULL_COLOR,
      borderDownColor: BEAR_COLOR,
      wickUpColor: BULL_COLOR,
      wickDownColor: BEAR_COLOR,
    });
    candleSeries.setData(seriesData.candles);

    if (seriesData.markers.length > 0) {
      createSeriesMarkers(candleSeries, seriesData.markers);
    }

    const volumeSeries = chart.addSeries(HistogramSeries, {
      priceFormat: { type: "volume" },
      priceScaleId: "volume",
      lastValueVisible: false,
      priceLineVisible: false,
    });
    volumeSeries.setData(seriesData.volume);
    chart.priceScale("volume").applyOptions({
      scaleMargins: { top: 0.78, bottom: 0 },
    });

    const smaSeries = chart.addSeries(LineSeries, {
      color: SMA_COLOR,
      lineWidth: 2,
      priceLineVisible: false,
      lastValueVisible: true,
      title: "SMA 10",
      visible: showSMARef.current,
    });
    smaSeries.setData(seriesData.sma);
    smaSeriesRef.current = smaSeries;

    const emaSeries = chart.addSeries(LineSeries, {
      color: EMA_COLOR,
      lineWidth: 2,
      priceLineVisible: false,
      lastValueVisible: true,
      title: "EMA 10",
      visible: showEMARef.current,
    });
    emaSeries.setData(seriesData.ema);
    emaSeriesRef.current = emaSeries;

    chart.timeScale().fitContent();

    const handleCrosshairMove = (param) => {
      const point = param?.point;
      if (
        !point ||
        !param.time ||
        point.x < 0 ||
        point.y < 0 ||
        point.x > container.clientWidth ||
        point.y > container.clientHeight
      ) {
        setTooltip(null);
        return;
      }

      const key = formatTimeKey(param.time);
      const row = key ? seriesData.rowMap.get(key) : null;
      if (!row) {
        setTooltip(null);
        return;
      }

      const tooltipWidth = 228;
      const tooltipHeight = 166;
      const offset = 16;

      let left = point.x + offset;
      if (left + tooltipWidth > container.clientWidth - 8) {
        left = point.x - tooltipWidth - offset;
      }
      left = Math.max(8, left);

      let top = point.y - tooltipHeight / 2;
      top = Math.max(8, Math.min(top, container.clientHeight - tooltipHeight - 8));

      setTooltip({ row, left, top });
    };

    chart.subscribeCrosshairMove(handleCrosshairMove);

    const resizeObserver = new ResizeObserver((entries) => {
      const width = Math.floor(entries[0]?.contentRect?.width ?? container.clientWidth);
      if (width > 0) chart.applyOptions({ width });
    });
    resizeObserver.observe(container);

    return () => {
      resizeObserver.disconnect();
      chart.unsubscribeCrosshairMove(handleCrosshairMove);
      smaSeriesRef.current = null;
      emaSeriesRef.current = null;
      chart.remove();
      setTooltip(null);
    };
  }, [seriesData, height]);

  const patternMeta = tooltip ? PATTERN_META[tooltip.row.Pattern] : null;
  const isTooltipBullish = tooltip ? tooltip.row.Close >= tooltip.row.Open : true;

  return (
    <section className="rounded-xl border border-[#1F2937] bg-[#111827] p-5">
      <div className="mb-3.5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <CandlestickIcon className="h-4.5 w-4.5 text-[#10B981]" />
          <div>
            <h2 className="text-sm font-semibold text-slate-100">
              {ticker} Candlestick Chart & Technical Overlays
            </h2>
            <p className="text-xs text-slate-500">
              {seriesData.candles.length} daily bars • Volume histogram • Detected pattern markers
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <OverlayToggle
            label="SMA 10"
            color={SMA_COLOR}
            active={showSMA}
            onClick={() => setShowSMA((prev) => !prev)}
          />
          <OverlayToggle
            label="EMA 10"
            color={EMA_COLOR}
            active={showEMA}
            onClick={() => setShowEMA((prev) => !prev)}
          />
        </div>
      </div>

      {seriesData.candles.length === 0 ? (
        <div
          className="flex items-center justify-center rounded-lg border border-[#1F2937] text-sm text-slate-500"
          style={{ height }}
        >
          No market data available for this ticker.
        </div>
      ) : (
        <div className="relative w-full" style={{ height }}>
          <div ref={chartContainerRef} className="w-full" style={{ height }} />

          {tooltip && (
            <div
              className="pointer-events-none absolute z-10 w-[228px] rounded-lg border border-slate-700 bg-slate-900/95 p-3 text-xs text-slate-200 shadow-2xl backdrop-blur-sm"
              style={{ left: tooltip.left, top: tooltip.top }}
            >
              <div className="mb-2 flex items-center justify-between border-b border-[#1F2937] pb-1.5">
                <span className="font-mono font-semibold text-slate-100">{tooltip.row.Date}</span>
                <span
                  className="rounded px-1.5 py-0.5 text-[10px] font-medium"
                  style={{
                    background: patternMeta ? patternMeta.badgeBg : GRID_COLOR,
                    color: patternMeta ? patternMeta.badgeText : TEXT_COLOR,
                  }}
                >
                  {tooltip.row.Pattern}
                </span>
              </div>

              <div className="grid grid-cols-2 gap-x-3 gap-y-0.5 font-mono tabular-nums">
                <TooltipMetric label="O" value={formatMoney(tooltip.row.Open, currencySymbol)} />
                <TooltipMetric label="H" value={formatMoney(tooltip.row.High, currencySymbol)} />
                <TooltipMetric label="L" value={formatMoney(tooltip.row.Low, currencySymbol)} />
                <TooltipMetric
                  label="C"
                  value={formatMoney(tooltip.row.Close, currencySymbol)}
                  valueColor={isTooltipBullish ? BULL_COLOR : BEAR_COLOR}
                />
                <TooltipMetric label="Vol" value={formatVolume(tooltip.row.Volume)} />
                <TooltipMetric
                  label="RSI"
                  value={
                    Number.isFinite(Number(tooltip.row.RSI_14))
                      ? Number(tooltip.row.RSI_14).toFixed(1)
                      : "—"
                  }
                />
              </div>

              {(showSMA || showEMA) && (
                <div className="mt-2 flex items-center justify-between border-t border-[#1F2937] pt-1.5 font-mono text-[11px] tabular-nums">
                  {showSMA && (
                    <span style={{ color: SMA_COLOR }}>
                      SMA: {formatMoney(tooltip.row.SMA_10, currencySymbol)}
                    </span>
                  )}
                  {showEMA && (
                    <span style={{ color: EMA_COLOR }}>
                      EMA: {formatMoney(tooltip.row.EMA_10, currencySymbol)}
                    </span>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500">
        <div className="flex flex-wrap gap-x-3 gap-y-1">
          <span><strong className="text-[#10B981]">▲ BE/H/IH/MS/3WS</strong> Bullish</span>
          <span><strong className="text-[#EF4444]">▼ BrE/SS/ES/3BC</strong> Bearish</span>
          <span><strong className="text-slate-400">● D</strong> Doji</span>
        </div>
        <span>Drag to pan • Scroll to zoom</span>
      </div>
    </section>
  );
}

function OverlayToggle({ label, color, active, onClick }) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={active}
      className={`inline-flex cursor-pointer items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors ${
        active
          ? "bg-[#1F2937] text-slate-100"
          : "border-[#374151] bg-[#0B0F19] text-slate-500 hover:text-slate-300"
      }`}
      style={{ borderColor: active ? color : undefined }}
    >
      <span
        className="h-2 w-2 rounded-full"
        style={{ background: active ? color : "#475569" }}
      />
      {label}
    </button>
  );
}

function TooltipMetric({ label, value, valueColor = "#F8FAFC" }) {
  return (
    <div className="flex items-center justify-between gap-1.5">
      <span className="text-slate-400">{label}</span>
      <span className="font-medium" style={{ color: valueColor }}>
        {value}
      </span>
    </div>
  );
}
