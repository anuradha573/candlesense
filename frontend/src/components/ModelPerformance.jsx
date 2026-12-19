import { BarChart3, Trophy } from "lucide-react";

function formatPct(val) {
  return typeof val === "number" && Number.isFinite(val) ? `${(val * 100).toFixed(1)}%` : "N/A";
}

function formatGap(val) {
  if (typeof val !== "number" || !Number.isFinite(val)) return "N/A";
  const pct = (val * 100).toFixed(1);
  return `${val >= 0 ? "+" : ""}${pct}%`;
}

function formatAuc(val) {
  return typeof val === "number" && Number.isFinite(val) ? val.toFixed(3) : "N/A";
}

export default function ModelPerformance({ performance }) {
  if (!performance || !Array.isArray(performance.models)) return null;

  const {
    ticker,
    split,
    total_rows: totalRows,
    train_rows: trainRows,
    test_rows: testRows,
    train_date_range: trainRange,
    test_date_range: testRange,
    baseline_accuracy: baselineAcc,
    best_model: bestModel,
    models,
  } = performance;

  const mlModels = models.filter((m) => !m.is_baseline);

  return (
    <section className="rounded-xl border border-[#1F2937] bg-[#111827] p-5">
      <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <BarChart3 className="h-4.5 w-4.5 text-[#10B981]" />
          <div>
            <h2 className="text-sm font-semibold text-slate-100">
              Model Performance Comparison ({ticker})
            </h2>
            <p className="text-xs text-slate-500">
              Out-of-sample evaluation on unseen future dates ({split}, {totalRows} rows) vs. Naive Majority Baseline ({formatPct(baselineAcc)})
            </p>
          </div>
        </div>

        <div className="flex flex-wrap gap-2 font-mono text-[11px] text-slate-400">
          <span className="rounded-md border border-[#1F2937] bg-[#0B0F19] px-2.5 py-1">
            Train: {trainRows} ({trainRange?.start} → {trainRange?.end})
          </span>
          <span className="rounded-md border border-[#1F2937] bg-[#0B0F19] px-2.5 py-1">
            Test: {testRows} ({testRange?.start} → {testRange?.end})
          </span>
        </div>
      </div>

      {/* Comparison Table */}
      <div className="mb-5 overflow-x-auto">
        <table className="w-full border-collapse text-left text-xs sm:text-sm">
          <thead>
            <tr className="border-b border-[#1F2937] text-slate-400">
              <th className="px-2.5 py-2.5 font-medium">Model</th>
              <th className="px-2.5 py-2.5 font-medium">Train Acc</th>
              <th className="px-2.5 py-2.5 font-medium">Test Acc</th>
              <th className="px-2.5 py-2.5 font-medium">Overfit Gap</th>
              <th className="px-2.5 py-2.5 font-medium">vs. Naive</th>
              <th className="px-2.5 py-2.5 font-medium">Precision</th>
              <th className="px-2.5 py-2.5 font-medium">Recall</th>
              <th className="px-2.5 py-2.5 font-medium">F1-Score</th>
              <th className="px-2.5 py-2.5 font-medium">ROC-AUC</th>
            </tr>
          </thead>
          <tbody>
            {models.map((item) => {
              const isBaseline = Boolean(item.is_baseline);
              const isBest = !isBaseline && item.model === bestModel;
              const deltaNaive =
                !isBaseline &&
                typeof item.accuracy === "number" &&
                typeof baselineAcc === "number"
                  ? item.accuracy - baselineAcc
                  : null;
              const highOverfit = typeof item.overfit_gap === "number" && item.overfit_gap > 0.12;

              return (
                <tr
                  key={item.model}
                  className={`border-b border-[#1F2937]/80 ${
                    isBaseline
                      ? "bg-slate-900/60 text-slate-400"
                      : isBest
                        ? "bg-[#10B981]/6"
                        : "hover:bg-[#0B0F19]/50"
                  }`}
                >
                  <td className="px-2.5 py-2.5 font-semibold text-slate-100">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className={isBaseline ? "text-slate-400 font-medium" : ""}>
                        {item.model}
                      </span>
                      {isBaseline && (
                        <span className="rounded-md bg-slate-800 px-2 py-0.5 text-[10px] font-medium text-slate-400">
                          Reference
                        </span>
                      )}
                      {isBest && (
                        <span className="inline-flex items-center gap-1 rounded-md bg-[#064E3B] px-2 py-0.5 text-[10px] font-semibold text-[#6EE7B7]">
                          <Trophy className="h-3 w-3" /> Top ML
                        </span>
                      )}
                    </div>
                  </td>
                  <td className="px-2.5 py-2.5 font-mono text-slate-300 tabular-nums">
                    {formatPct(item.train_accuracy)}
                  </td>
                  <td
                    className={`px-2.5 py-2.5 font-mono tabular-nums ${
                      isBest ? "font-bold text-[#6EE7B7]" : "text-slate-200"
                    }`}
                  >
                    {formatPct(item.accuracy)}
                  </td>
                  <td
                    className={`px-2.5 py-2.5 font-mono tabular-nums ${
                      highOverfit ? "text-amber-300" : "text-slate-400"
                    }`}
                  >
                    {formatGap(item.overfit_gap)}
                  </td>
                  <td className="px-2.5 py-2.5 font-mono tabular-nums">
                    {isBaseline || deltaNaive === null ? (
                      <span className="text-slate-500">—</span>
                    ) : (
                      <span
                        className={`rounded px-1.5 py-0.5 text-[11px] font-semibold ${
                          deltaNaive > 0
                            ? "bg-[#064E3B] text-[#6EE7B7]"
                            : deltaNaive < 0
                              ? "bg-[#450A0A] text-[#FCA5A5]"
                              : "bg-slate-800 text-slate-300"
                        }`}
                      >
                        {formatGap(deltaNaive)}
                      </span>
                    )}
                  </td>
                  <td className="px-2.5 py-2.5 font-mono text-slate-200 tabular-nums">
                    {formatPct(item.precision)}
                  </td>
                  <td className="px-2.5 py-2.5 font-mono text-slate-200 tabular-nums">
                    {formatPct(item.recall)}
                  </td>
                  <td className="px-2.5 py-2.5 font-mono text-slate-200 tabular-nums">
                    {formatPct(item.f1_score)}
                  </td>
                  <td className="px-2.5 py-2.5 font-mono text-slate-200 tabular-nums">
                    {formatAuc(item.roc_auc)}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Confusion Matrices */}
      <div>
        <h3 className="mb-2.5 text-xs font-semibold uppercase tracking-wider text-slate-400">
          Confusion Matrices (rows = Actual, cols = Predicted)
        </h3>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
          {mlModels.map((item) => (
            <ConfusionMatrixCard
              key={item.model}
              modelName={item.model}
              cm={item.confusion_matrix}
              isBest={item.model === bestModel}
            />
          ))}
        </div>
      </div>

      <p className="mt-3 text-[11px] text-slate-500">
        Zero shuffling, scale-invariant stationary features, and StandardScaler fit only on the training split. Daily equity direction is inherently noisy — compare Test Accuracy directly against the Naive Baseline and inspect Overfit Gap.
      </p>
    </section>
  );
}

function ConfusionMatrixCard({ modelName, cm, isBest }) {
  const tn = cm?.tn ?? 0;
  const fp = cm?.fp ?? 0;
  const fn = cm?.fn ?? 0;
  const tp = cm?.tp ?? 0;
  const maxVal = Math.max(1, tn, fp, fn, tp);

  const cellStyle = (val, isCorrect) => {
    const intensity = 0.12 + (val / maxVal) * 0.34;
    return {
      background: isCorrect
        ? `rgba(16, 185, 129, ${intensity.toFixed(2)})`
        : `rgba(239, 68, 68, ${intensity.toFixed(2)})`,
      borderColor: isCorrect ? "rgba(16, 185, 129, 0.35)" : "rgba(239, 68, 68, 0.3)",
    };
  };

  return (
    <div
      className={`rounded-xl border bg-[#0B0F19] p-3.5 ${
        isBest ? "border-[#10B981]/40" : "border-[#1F2937]"
      }`}
    >
      <div className="mb-2.5 text-xs font-semibold text-slate-200">{modelName}</div>
      <div className="grid grid-cols-[58px_1fr_1fr] items-center gap-1.5 text-[11px]">
        <div />
        <div className="text-center text-slate-400">Pred 0</div>
        <div className="text-center text-slate-400">Pred 1</div>

        <div className="text-slate-400">Act 0</div>
        <div className="rounded-lg border p-2 text-center font-mono tabular-nums" style={cellStyle(tn, true)}>
          <div className="text-sm font-bold text-slate-100">{tn}</div>
          <div className="text-[10px] text-[#6EE7B7]">TN</div>
        </div>
        <div className="rounded-lg border p-2 text-center font-mono tabular-nums" style={cellStyle(fp, false)}>
          <div className="text-sm font-bold text-slate-100">{fp}</div>
          <div className="text-[10px] text-[#FCA5A5]">FP</div>
        </div>

        <div className="text-slate-400">Act 1</div>
        <div className="rounded-lg border p-2 text-center font-mono tabular-nums" style={cellStyle(fn, false)}>
          <div className="text-sm font-bold text-slate-100">{fn}</div>
          <div className="text-[10px] text-[#FCA5A5]">FN</div>
        </div>
        <div className="rounded-lg border p-2 text-center font-mono tabular-nums" style={cellStyle(tp, true)}>
          <div className="text-sm font-bold text-slate-100">{tp}</div>
          <div className="text-[10px] text-[#6EE7B7]">TP</div>
        </div>
      </div>
    </div>
  );
}
