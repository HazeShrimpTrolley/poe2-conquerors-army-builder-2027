import { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import ArmyComposer from "./components/ArmyComposer";
import CommanderTracker from "./components/CommanderTracker";
import CostCalculator from "./components/CostCalculator";
import type { DescribeResponse, TabId } from "./types";

const TABS: { id: TabId; label: string; hint: string }[] = [
  { id: "composition", label: "Composition", hint: "Army builder and counter matrix" },
  { id: "cost", label: "Cost", hint: "Recruit gold, supplies, and keep" },
  { id: "commanders", label: "Commanders", hint: "Roster and atlas maps" },
];

const FALLBACK_COUNTS: Record<string, number> = {
  Raiders: 4,
  Archers: 2,
  Mystics: 1,
  Phalanx: 3,
  Cavalry: 1,
  "Siege Engines": 1,
};

export default function App() {
  const [activeTab, setActiveTab] = useState<TabId>("composition");
  const [describe, setDescribe] = useState<DescribeResponse | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [faction, setFaction] = useState("karui");
  const [unitCounts, setUnitCounts] = useState<Record<string, number>>(FALLBACK_COUNTS);

  const load = useCallback(async () => {
    try {
      setLoadError(null);
      const info = await api.describe();
      setDescribe(info);
      setFaction(info.defaults.faction);
      setUnitCounts({ ...info.defaults.unit_counts });
    } catch (error) {
      setLoadError(error instanceof Error ? error.message : String(error));
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const handleUnitChange = useCallback((unit: string, count: number) => {
    setUnitCounts((current) => ({ ...current, [unit]: count }));
  }, []);

  const handleReset = useCallback(() => {
    setUnitCounts(describe ? { ...describe.defaults.unit_counts } : { ...FALLBACK_COUNTS });
  }, [describe]);

  const factions = describe?.factions ?? [];
  const units = describe?.units ?? Object.keys(FALLBACK_COUNTS);

  return (
    <div className="app">
      <header className="app-header">
        <div>
          <h1>PoE 2 Conquerors Army Builder</h1>
          <p className="subtitle">
            Read-only army planner: composition, counter matrix, recruit costs, and commanders.
          </p>
        </div>
        <span className="badge badge--readonly">read-only</span>
      </header>

      {loadError && (
        <div className="notice notice--error" role="alert">
          <span>
            <strong>Backend is not connected.</strong> {loadError}
          </span>
          <button type="button" className="btn btn--small" onClick={() => void load()}>
            Retry
          </button>
        </div>
      )}

      <nav className="tabs" role="tablist" aria-label="Builder sections">
        {TABS.map((tab) => (
          <button
            key={tab.id}
            type="button"
            role="tab"
            aria-selected={activeTab === tab.id}
            className={`tab ${activeTab === tab.id ? "tab--active" : ""}`}
            onClick={() => setActiveTab(tab.id)}
          >
            <span className="tab__label">{tab.label}</span>
            <span className="tab__hint">{tab.hint}</span>
          </button>
        ))}
      </nav>

      <main className="tab-panel" role="tabpanel">
        {activeTab === "composition" && (
          <ArmyComposer
            factions={factions}
            units={units}
            faction={faction}
            unitCounts={unitCounts}
            onFactionChange={setFaction}
            onUnitChange={handleUnitChange}
            onReset={handleReset}
          />
        )}
        {activeTab === "cost" && <CostCalculator units={units} unitCounts={unitCounts} />}
        {activeTab === "commanders" && <CommanderTracker />}
      </main>

      <footer className="app-footer">
        <span>
          Planning calculator only. Does not read game memory, game files, or game network traffic.
        </span>
        <span>{describe ? `v${describe.version}` : ""}</span>
      </footer>
    </div>
  );
}
