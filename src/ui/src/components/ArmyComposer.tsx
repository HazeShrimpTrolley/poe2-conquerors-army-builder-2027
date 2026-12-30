import { useEffect, useRef, useState } from "react";
import { api } from "../api";
import type { ArmyResult, CounterInfo, FactionOption } from "../types";

interface ArmyComposerProps {
  factions: FactionOption[];
  units: string[];
  faction: string;
  unitCounts: Record<string, number>;
  onFactionChange: (faction: string) => void;
  onUnitChange: (unit: string, count: number) => void;
  onReset: () => void;
}

function parseCount(raw: string): number {
  const parsed = Number.parseInt(raw, 10);
  return Number.isFinite(parsed) && parsed > 0 ? parsed : 0;
}

function orderedCounts(units: string[], unitCounts: Record<string, number>): Record<string, number> {
  const payload: Record<string, number> = {};
  for (const unit of units) {
    payload[unit] = unitCounts[unit] ?? 0;
  }
  return payload;
}

export default function ArmyComposer({
  factions,
  units,
  faction,
  unitCounts,
  onFactionChange,
  onUnitChange,
  onReset,
}: ArmyComposerProps) {
  const [result, setResult] = useState<ArmyResult | null>(null);
  const [matrix, setMatrix] = useState<CounterInfo[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const requestId = useRef(0);

  useEffect(() => {
    if (!faction || units.length === 0) {
      return;
    }
    const current = ++requestId.current;
    setLoading(true);
    setError(null);
    api
      .compose(faction, orderedCounts(units, unitCounts))
      .then((next) => {
        if (current === requestId.current) {
          setResult(next);
        }
      })
      .catch((err: unknown) => {
        if (current === requestId.current) {
          setError(err instanceof Error ? err.message : String(err));
        }
      })
      .finally(() => {
        if (current === requestId.current) {
          setLoading(false);
        }
      });
  }, [faction, units, unitCounts]);

  useEffect(() => {
    let active = true;
    api
      .counters()
      .then((rows) => {
        if (active) {
          setMatrix(rows);
        }
      })
      .catch(() => {
        if (active) {
          setMatrix([]);
        }
      });
    return () => {
      active = false;
    };
  }, []);

  const selectedFaction = factions.find((item) => item.key === faction) ?? null;
  const matrixByUnit = new Map<string, CounterInfo>();
  for (const row of matrix) {
    matrixByUnit.set(row.unit_type, row);
  }
  const totalUnits = result?.total_units ?? 0;

  return (
    <section className="composition">
      {factions.length > 0 && (
        <div className="card">
          <h2>Choose a faction</h2>
          <div className="choice-grid">
            {factions.map((item) => (
              <button
                key={item.key}
                type="button"
                className={`choice ${faction === item.key ? "choice--active" : ""}`}
                aria-pressed={faction === item.key}
                onClick={() => onFactionChange(item.key)}
              >
                <span className="choice__label">{item.label}</span>
                <span className="choice__hint">{item.style}</span>
              </button>
            ))}
          </div>
          {selectedFaction && (
            <p className="muted">
              {selectedFaction.notes} Favored units: {selectedFaction.favored_units.join(", ")}.
            </p>
          )}
        </div>
      )}

      <div className="card">
        <div className="section-head">
          <div>
            <h2>Unit counts</h2>
            <p className="muted">Set how many of each unit to recruit. Counts update the composition live.</p>
          </div>
          <button type="button" className="btn btn--small" onClick={onReset}>
            Reset to sample army
          </button>
        </div>

        <ul className="unit-list">
          {units.map((unit) => {
            const count = unitCounts[unit] ?? 0;
            const info = matrixByUnit.get(unit);
            const favored = selectedFaction?.favored_units.includes(unit) ?? false;
            return (
              <li key={unit} className={`unit-item ${count > 0 ? "unit-item--active" : ""}`}>
                <div className="unit-item__main">
                  <div className="unit-item__title">
                    <strong>{unit}</strong>
                    {favored && <span className="pill pill--info">Favored</span>}
                  </div>
                  <span className="unit-item__meta">
                    {info
                      ? `Strong vs ${info.strong_against.join(", ")} · Weak vs ${info.weak_against.join(", ")}`
                      : "Counter data loads with the backend."}
                  </span>
                </div>
                <div className="stepper">
                  <button
                    type="button"
                    className="stepper__btn"
                    aria-label={`Remove one ${unit}`}
                    disabled={count <= 0}
                    onClick={() => onUnitChange(unit, Math.max(0, count - 1))}
                  >
                    −
                  </button>
                  <input
                    className="stepper__input"
                    type="number"
                    min={0}
                    step={1}
                    value={count}
                    aria-label={`${unit} count`}
                    onChange={(event) => onUnitChange(unit, parseCount(event.target.value))}
                  />
                  <button
                    type="button"
                    className="stepper__btn"
                    aria-label={`Add one ${unit}`}
                    onClick={() => onUnitChange(unit, count + 1)}
                  >
                    +
                  </button>
                </div>
              </li>
            );
          })}
        </ul>
      </div>

      {error && (
        <div className="notice notice--error" role="alert">
          {error}
        </div>
      )}

      {result && (
        <>
          <div className="summary-grid">
            <article className="card">
              <h2>Army composition</h2>
              <div className="next-title">
                <span className="next-name">
                  {totalUnits} {totalUnits === 1 ? "recruit" : "recruits"}
                </span>
                <span className="pill pill--info">{result.faction_label}</span>
              </div>
              {Object.keys(result.composition).length > 0 ? (
                <div className="composition-chips">
                  {Object.entries(result.composition).map(([unit, count]) => (
                    <span key={unit} className="chip">
                      {unit} × {count}
                    </span>
                  ))}
                </div>
              ) : (
                <p className="muted">No units selected yet. Raise a count above zero to start the army.</p>
              )}
              <dl className="stats">
                <div>
                  <dt>Total recruits</dt>
                  <dd>{result.total_units}</dd>
                </div>
                <div>
                  <dt>Unit types used</dt>
                  <dd>{Object.keys(result.composition).length} / {units.length}</dd>
                </div>
              </dl>
            </article>

            <article className="card">
              <h2>Matchups</h2>
              <div className="matchup-block">
                <h3 className="matchup-title matchup-title--danger">Weak to</h3>
                {result.weaknesses.length > 0 ? (
                  <div className="tag-list">
                    {result.weaknesses.map((unit) => (
                      <span key={unit} className="tag tag--danger">
                        {unit}
                      </span>
                    ))}
                  </div>
                ) : (
                  <p className="muted">No enemy unit type threatens this composition.</p>
                )}
              </div>
              <div className="matchup-block">
                <h3 className="matchup-title matchup-title--ok">Counters</h3>
                {result.counters.length > 0 ? (
                  <div className="tag-list">
                    {result.counters.map((unit) => (
                      <span key={unit} className="tag tag--ok">
                        {unit}
                      </span>
                    ))}
                  </div>
                ) : (
                  <p className="muted">No enemy unit type is countered by this composition.</p>
                )}
              </div>
              <p className="muted">
                Weaknesses are enemy unit types that beat at least one unit present; counters are enemy unit
                types that at least one unit present can beat.
              </p>
            </article>
          </div>

          <div className="card">
            <h2>Planner notes</h2>
            <ul className="notes">
              {result.notes.map((note) => (
                <li key={note}>{note}</li>
              ))}
            </ul>
          </div>
        </>
      )}

      {loading && !result && (
        <div className="card">
          <p className="muted">Calculating...</p>
        </div>
      )}

      {matrix.length > 0 && (
        <div className="card">
          <div className="section-head">
            <div>
              <h2>Counter matrix</h2>
              <p className="muted">
                Each unit type is strong against two unit types and weak against two unit types.
              </p>
            </div>
          </div>
          <div className="table-wrap">
            <table className="matrix">
              <thead>
                <tr>
                  <th>Unit type</th>
                  <th>Strong against</th>
                  <th>Weak against</th>
                </tr>
              </thead>
              <tbody>
                {matrix.map((row) => (
                  <tr key={row.unit_type}>
                    <td>
                      <strong>{row.unit_type}</strong>
                    </td>
                    <td>
                      <div className="tag-list">
                        {row.strong_against.map((unit) => (
                          <span key={unit} className="tag tag--ok">
                            {unit}
                          </span>
                        ))}
                      </div>
                    </td>
                    <td>
                      <div className="tag-list">
                        {row.weak_against.map((unit) => (
                          <span key={unit} className="tag tag--danger">
                            {unit}
                          </span>
                        ))}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </section>
  );
}
