import { useEffect, useState } from "react";
import { api } from "../api";
import type { CostResult } from "../types";

interface CostCalculatorProps {
  units: string[];
  unitCounts: Record<string, number>;
}

function formatNumber(value: number): string {
  return value.toLocaleString("en-US");
}

function orderedCounts(units: string[], unitCounts: Record<string, number>): Record<string, number> {
  const payload: Record<string, number> = {};
  for (const unit of units) {
    payload[unit] = unitCounts[unit] ?? 0;
  }
  return payload;
}

export default function CostCalculator({ units, unitCounts }: CostCalculatorProps) {
  const [result, setResult] = useState<CostResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (units.length === 0) {
      return;
    }
    let cancelled = false;
    setLoading(true);
    setError(null);
    api
      .cost(orderedCounts(units, unitCounts))
      .then((next) => {
        if (!cancelled) {
          setResult(next);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : String(err));
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [units, unitCounts]);

  return (
    <section className="cost">
      <div className="card">
        <h2>Recruit and keep costs</h2>
        <p className="muted">
          Totals follow the composition built in the Composition tab. Change unit counts there to update
          gold, supplies, and daily keep costs here.
        </p>
        <dl className="stats">
          <div>
            <dt>Units in roster</dt>
            <dd>{result ? formatNumber(result.total_units) : "—"}</dd>
          </div>
          <div>
            <dt>Campaign pace</dt>
            <dd>Daily keep</dd>
          </div>
        </dl>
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
              <h2>Recruit totals</h2>
              <div className="next-title">
                <span className="next-name">{formatNumber(result.gold)} gold</span>
                <span className="pill pill--info">One-time cost</span>
              </div>
              <dl className="stats">
                <div>
                  <dt>Gold</dt>
                  <dd>{formatNumber(result.gold)}</dd>
                </div>
                <div>
                  <dt>Supplies</dt>
                  <dd>{formatNumber(result.supplies)}</dd>
                </div>
                <div>
                  <dt>Daily keep</dt>
                  <dd>{formatNumber(result.keep_total)} gold</dd>
                </div>
                <div>
                  <dt>Recruits</dt>
                  <dd>{formatNumber(result.total_units)}</dd>
                </div>
              </dl>
            </article>

            <article className="card">
              <h2>How costs are calculated</h2>
              <ul className="notes">
                <li>Gold is spent once per recruit, based on the unit cost table.</li>
                <li>Supplies are spent once per recruit and do not recur in this estimate.</li>
                <li>
                  Keep total is the daily gold needed to keep the whole army fielded:{" "}
                  {formatNumber(result.keep_total)} gold per day at the current composition.
                </li>
                <li>Figures are static planning estimates, not live market prices.</li>
              </ul>
            </article>
          </div>

          <div className="card">
            <h2>Cost breakdown</h2>
            {result.breakdown.length > 0 ? (
              <div className="table-wrap">
                <table className="matrix">
                  <thead>
                    <tr>
                      <th>Unit</th>
                      <th className="matrix__num">Count</th>
                      <th className="matrix__num">Gold</th>
                      <th className="matrix__num">Supplies</th>
                      <th className="matrix__num">Daily keep</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.breakdown.map((line) => (
                      <tr key={line.unit}>
                        <td>
                          <strong>{line.unit}</strong>
                        </td>
                        <td className="matrix__num">{formatNumber(line.count)}</td>
                        <td className="matrix__num">{formatNumber(line.gold)}</td>
                        <td className="matrix__num">{formatNumber(line.supplies)}</td>
                        <td className="matrix__num">{formatNumber(line.keep)}</td>
                      </tr>
                    ))}
                  </tbody>
                  <tfoot>
                    <tr>
                      <td>
                        <strong>Total</strong>
                      </td>
                      <td className="matrix__num">{formatNumber(result.total_units)}</td>
                      <td className="matrix__num">{formatNumber(result.gold)}</td>
                      <td className="matrix__num">{formatNumber(result.supplies)}</td>
                      <td className="matrix__num">{formatNumber(result.keep_total)}</td>
                    </tr>
                  </tfoot>
                </table>
              </div>
            ) : (
              <p className="muted">
                No units selected. Add recruits in the Composition tab to see the cost breakdown.
              </p>
            )}
            <p className="muted">{loading ? "Recalculating..." : "Totals update as unit counts change."}</p>
          </div>
        </>
      )}

      {loading && !result && (
        <div className="card">
          <p className="muted">Calculating...</p>
        </div>
      )}
    </section>
  );
}
