import {
  LayoutDashboard,
  CandlestickChart,
  Layers,
  Gauge,
  BrainCircuit,
} from "lucide-react";

export const NAV_ITEMS = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "chart", label: "Chart Studio", icon: CandlestickChart },
  { id: "patterns", label: "Patterns", icon: Layers },
  { id: "indicators", label: "Indicators", icon: Gauge },
  { id: "models", label: "Model Lab", icon: BrainCircuit },
];
