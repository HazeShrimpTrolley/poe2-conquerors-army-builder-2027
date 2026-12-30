import type {
  ArmyResult,
  Commander,
  CostResult,
  CounterInfo,
  DescribeResponse,
} from "./types";

interface ArmyBuilderBridge {
  request(method: string, params?: Record<string, unknown>): Promise<unknown>;
}

declare global {
  interface Window {
    armyBuilder?: ArmyBuilderBridge;
  }
}

export function hasBridge(): boolean {
  return typeof window !== "undefined" && typeof window.armyBuilder?.request === "function";
}

function bridge(): ArmyBuilderBridge {
  if (!window.armyBuilder) {
    throw new Error(
      "Desktop bridge is not connected. Start the app with `npm run desktop` from src/ui (see docs/NOTES.md).",
    );
  }
  return window.armyBuilder;
}

async function call<T>(method: string, params?: Record<string, unknown>): Promise<T> {
  return (await bridge().request(method, params)) as T;
}

export const api = {
  describe: () => call<DescribeResponse>("describe"),

  compose: (faction: string, units: Record<string, number>) =>
    call<ArmyResult>("compose", { faction, units }),

  cost: (composition: Record<string, number>) =>
    call<CostResult>("cost", { composition }),

  counter: (unit_type: string) => call<CounterInfo>("counter", { unit_type }),

  counters: () => call<CounterInfo[]>("counters"),

  commanders: () => call<Commander[]>("commanders"),
};
