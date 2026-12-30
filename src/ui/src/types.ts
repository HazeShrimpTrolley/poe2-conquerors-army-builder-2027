export interface FactionOption {
  key: string;
  label: string;
  style: string;
  favored_units: string[];
  notes: string;
}

export interface ArmyResult {
  composition: Record<string, number>;
  weaknesses: string[];
  counters: string[];
  faction: string;
  faction_label: string;
  total_units: number;
  favored_units: string[];
  notes: string[];
}

export interface UnitCost {
  unit: string;
  gold: number;
  supplies: number;
  keep: number;
}

export interface CostLine {
  unit: string;
  count: number;
  gold: number;
  supplies: number;
  keep: number;
}

export interface CostResult {
  gold: number;
  supplies: number;
  keep_total: number;
  total_units: number;
  breakdown: CostLine[];
}

export interface CounterInfo {
  strong_against: string[];
  weak_against: string[];
  unit_type: string;
}

export interface Commander {
  name: string;
  bonuses: string[];
  atlas_maps: string[];
  title: string;
  faction: string;
  faction_label: string;
  notes: string;
}

export interface BuilderDefaults {
  faction: string;
  unit_counts: Record<string, number>;
}

export interface DescribeResponse {
  name: string;
  version: string;
  mode: string;
  factions: FactionOption[];
  units: string[];
  unit_costs: UnitCost[];
  defaults: BuilderDefaults;
}

export type TabId = "composition" | "cost" | "commanders";
