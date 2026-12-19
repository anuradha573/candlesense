from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    app: str
    status: str
    version: str
    database: str


class MarketDataBar(BaseModel):
    Date: str
    Open: float
    High: float
    Low: float
    Close: float
    Volume: float
    Return: float | None = None
    Open_Close_Pct: float | None = None
    Body: float | None = None
    Upper_Wick: float | None = None
    Lower_Wick: float | None = None
    Range: float | None = None
    SMA_10: float | None = None
    EMA_10: float | None = None
    RSI_14: float | None = None
    MACD: float | None = None
    MACD_Signal: float | None = None
    BB_Upper: float | None = None
    BB_Middle: float | None = None
    BB_Lower: float | None = None
    ATR_14: float | None = None
    Volatility_20: float | None = None
    Volume_Change: float | None = None
    Pattern: str = "None"
    Pattern_Bias: str = "None"


class MarketDataResponse(BaseModel):
    ticker: str
    data: list[MarketDataBar]


class PatternRow(BaseModel):
    Date: str
    Open: float
    High: float
    Low: float
    Close: float
    Volume: float
    Pattern: str
    Pattern_Bias: str = "None"
    RSI_14: float | None = None


class PatternSummaryItem(BaseModel):
    pattern: str
    count: int
    bias: str


class PatternsResponse(BaseModel):
    ticker: str
    total_bars: int
    total_detected: int
    summary: list[PatternSummaryItem] = Field(default_factory=list)
    data: list[PatternRow]


class PredictionResponse(BaseModel):
    ticker: str
    as_of_date: str
    latest_close: float
    latest_pattern: str
    predicted_direction: str
    bullish_probability_pct: float
    bearish_probability_pct: float
    model: str
    timestamp: str
    note: str


class ConfusionMatrixSchema(BaseModel):
    labels: list[int]
    matrix: list[list[int]]
    tn: int
    fp: int
    fn: int
    tp: int


class ModelMetricSchema(BaseModel):
    model: str
    is_baseline: bool = False
    train_accuracy: float | None = None
    accuracy: float | None = None
    overfit_gap: float | None = None
    beats_baseline: bool | None = None
    precision: float | None = None
    recall: float | None = None
    f1_score: float | None = None
    roc_auc: float | None = None
    confusion_matrix: ConfusionMatrixSchema


class DateRangeSchema(BaseModel):
    start: str
    end: str


class ModelPerformanceResponse(BaseModel):
    ticker: str
    split: str
    total_rows: int
    train_rows: int
    test_rows: int
    train_date_range: DateRangeSchema
    test_date_range: DateRangeSchema
    features: list[str]
    baseline_accuracy: float | None = None
    best_model: str
    models: list[ModelMetricSchema]
