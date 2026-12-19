import { CandlestickChart, X } from "lucide-react";
import { NAV_ITEMS } from "../services/navigation";

export default function Sidebar({ activePage, onSelectPage, mobileOpen, onCloseMobile }) {
  const navContent = (
    <div className="flex h-full flex-col justify-between bg-[#0B0F19] border-r border-[#1F2937] p-4">
      <div>
        <div className="mb-7 flex items-center justify-between px-2">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#10B981]/15 border border-[#10B981]/30 text-[#10B981]">
              <CandlestickChart className="h-4.5 w-4.5" />
            </div>
            <div>
              <div className="text-sm font-bold tracking-tight text-slate-100">
                AI <span className="text-[#10B981]">CandleSense</span>
              </div>
              <div className="text-[10px] uppercase tracking-wider text-slate-500">
                Market Analytics
              </div>
            </div>
          </div>
          <button
            type="button"
            onClick={onCloseMobile}
            aria-label="Close navigation menu"
            className="rounded-md p-1 text-slate-400 hover:bg-[#1F2937] hover:text-slate-100 lg:hidden"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <nav className="space-y-1">
          {NAV_ITEMS.map(({ id, label, icon }) => {
            const Icon = icon;
            const active = activePage === id;
            return (
              <button
                key={id}
                type="button"
                onClick={() => {
                  onSelectPage(id);
                  onCloseMobile();
                }}
                className={`flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-left text-sm font-medium transition-colors cursor-pointer ${
                  active
                    ? "bg-[#10B981]/12 text-[#6EE7B7] border border-[#10B981]/30"
                    : "text-slate-400 border border-transparent hover:bg-[#111827] hover:text-slate-100"
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{label}</span>
              </button>
            );
          })}
        </nav>
      </div>

      <div className="rounded-lg border border-[#1F2937] bg-[#111827] p-3 text-[11px] leading-relaxed text-slate-500">
        <div className="mb-1 font-semibold text-slate-300">Disclaimer</div>
        ML probabilities reflect historical patterns only — not financial advice or guaranteed returns.
      </div>
    </div>
  );

  return (
    <>
      <aside className="hidden lg:fixed lg:inset-y-0 lg:left-0 lg:z-30 lg:block lg:w-60">
        {navContent}
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/60 backdrop-blur-xs"
            onClick={onCloseMobile}
          />
          <aside className="relative z-50 w-64 max-w-[80vw]">{navContent}</aside>
        </div>
      )}
    </>
  );
}
