"use client";

import type { NavTab } from "@/lib/types";

interface AppHeaderProps {
  locationHint?: string;
  activeTab: NavTab;
  onNavigate: (tab: NavTab) => void;
  savedCount?: number;
}

const TABS: { id: NavTab; label: string }[] = [
  { id: "discover", label: "Discover" },
  { id: "saved", label: "Saved Picks" },
  { id: "how-ai-ranks", label: "How AI Ranks" },
];

export function AppHeader({
  locationHint = "Bangalore",
  activeTab,
  onNavigate,
  savedCount = 0,
}: AppHeaderProps) {
  const city = locationHint.split("—")[0]?.split(",")[0]?.trim() || "Bangalore";

  return (
    <header className="fixed top-0 left-0 right-0 z-50 border-b border-surface-container-highest bg-surface-container-lowest/90 backdrop-blur-xl">
      <div className="mx-auto flex h-16 max-w-content items-center justify-between gap-4 px-6">
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => onNavigate("discover")}
            className="flex items-center gap-2.5 focus:outline-none"
          >
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-primary-container to-[#92001c] text-sm font-bold text-white shadow-sm">
              T
            </span>
            <span className="text-lg font-semibold tracking-tight text-on-surface">
              TasteAI
            </span>
          </button>
          <span className="rounded-full border border-surface-container-highest bg-surface-container px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-on-surface-variant">
            Beta
          </span>
        </div>

        <nav className="flex items-center gap-1 overflow-x-auto scrollbar-none md:gap-1.5">
          {TABS.map((tab) => {
            const active = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => onNavigate(tab.id)}
                aria-current={active ? "page" : undefined}
                className={`shrink-0 rounded-lg px-3 py-2 text-xs font-semibold transition-all sm:px-3.5 ${
                  active
                    ? "bg-surface-container-high text-sm font-bold text-on-surface shadow-sm"
                    : "text-on-surface-variant hover:bg-surface-container hover:text-on-surface"
                }`}
              >
                {tab.label}
                {tab.id === "saved" && savedCount > 0 && (
                  <span className="ml-1.5 inline-flex h-[18px] min-w-[18px] items-center justify-center rounded-full bg-primary-container px-1 text-[10px] font-bold text-on-primary-container">
                    {savedCount}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        <div className="flex items-center gap-3">
          <div className="hidden items-center gap-1.5 rounded-full border border-surface-container-highest bg-surface-container px-3 py-1.5 text-xs font-semibold text-on-surface sm:flex">
            <span className="material-symbols-outlined text-[16px] text-secondary">
              location_on
            </span>
            <span>{city}</span>
          </div>
          <div className="flex h-8 w-8 cursor-default items-center justify-center rounded-full bg-primary shadow-sm">
            <span className="material-symbols-outlined text-[18px] text-on-primary">
              person
            </span>
          </div>
        </div>
      </div>
    </header>
  );
}
