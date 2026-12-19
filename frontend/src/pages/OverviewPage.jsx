import KpiCards from "../components/KpiCards";
import CandlestickChart from "../components/CandlestickChart";
import PredictionPanel from "../components/PredictionPanel";
import TechnicalIndicators from "../components/TechnicalIndicators";
import PatternsTable from "../components/PatternsTable";
import ModelPerformance from "../components/ModelPerformance";

export default function OverviewPage({
  activePage,
  displayTicker,
  currencySymbol,
  prediction,
  patternsResp,
  marketData,
  modelPerf,
}) {
  const latestRow = marketData.length > 0 ? marketData[marketData.length - 1] : null;
  const prevRow = marketData.length > 1 ? marketData[marketData.length - 2] : null;

  if (activePage === "chart") {
    return (
      <div className="space-y-5">
        <CandlestickChart
          data={marketData}
          ticker={displayTicker}
          currencySymbol={currencySymbol}
          height={540}
        />
        <TechnicalIndicators latestRow={latestRow} currencySymbol={currencySymbol} />
      </div>
    );
  }

  if (activePage === "patterns") {
    return (
      <div className="space-y-5">
        <PatternsTable patternsResp={patternsResp} currencySymbol={currencySymbol} />
      </div>
    );
  }

  if (activePage === "indicators") {
    return (
      <div className="space-y-5">
        <KpiCards
          prediction={prediction}
          latestRow={latestRow}
          prevRow={prevRow}
          currencySymbol={currencySymbol}
        />
        <TechnicalIndicators latestRow={latestRow} currencySymbol={currencySymbol} />
        <CandlestickChart
          data={marketData}
          ticker={displayTicker}
          currencySymbol={currencySymbol}
          height={380}
        />
      </div>
    );
  }

  if (activePage === "models") {
    return (
      <div className="space-y-5">
        <PredictionPanel prediction={prediction} />
        <ModelPerformance performance={modelPerf} />
      </div>
    );
  }

  // Default: full Overview dashboard
  return (
    <div className="space-y-5">
      <KpiCards
        prediction={prediction}
        latestRow={latestRow}
        prevRow={prevRow}
        currencySymbol={currencySymbol}
      />

      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
        <div className="xl:col-span-8">
          <CandlestickChart
            data={marketData}
            ticker={displayTicker}
            currencySymbol={currencySymbol}
            height={420}
          />
        </div>
        <div className="xl:col-span-4">
          <PredictionPanel prediction={prediction} />
        </div>
      </div>

      <TechnicalIndicators latestRow={latestRow} currencySymbol={currencySymbol} />

      <PatternsTable patternsResp={patternsResp} currencySymbol={currencySymbol} />

      <ModelPerformance performance={modelPerf} />
    </div>
  );
}
