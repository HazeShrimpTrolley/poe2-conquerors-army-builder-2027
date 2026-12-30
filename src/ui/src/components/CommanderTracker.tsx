import { useEffect, useState } from "react";
import { api } from "../api";
import type { Commander } from "../types";

function uniqueFactions(commanders: Commander[]): { key: string; label: string }[] {
  const seen = new Map<string, string>();
  for (const commander of commanders) {
    if (!seen.has(commander.faction)) {
      seen.set(commander.faction, commander.faction_label);
    }
  }
  return Array.from(seen.entries()).map(([key, label]) => ({ key, label }));
}

export default function CommanderTracker() {
  const [commanders, setCommanders] = useState<Commander[]>([]);
  const [recruited, setRecruited] = useState<string[]>([]);
  const [factionFilter, setFactionFilter] = useState<string>("all");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    api
      .commanders()
      .then((rows) => {
        if (active) {
          setCommanders(rows);
        }
      })
      .catch((err: unknown) => {
        if (active) {
          setError(err instanceof Error ? err.message : String(err));
        }
      })
      .finally(() => {
        if (active) {
          setLoading(false);
        }
      });
    return () => {
      active = false;
    };
  }, []);

  const toggleRecruited = (name: string) => {
    setRecruited((current) =>
      current.includes(name) ? current.filter((item) => item !== name) : [...current, name],
    );
  };

  const factions = uniqueFactions(commanders);
  const visible = commanders.filter(
    (commander) => factionFilter === "all" || commander.faction === factionFilter,
  );
  const progress = commanders.length > 0 ? Math.round((recruited.length / commanders.length) * 100) : 0;

  return (
    <section className="commanders">
      <div className="card">
        <div className="section-head">
          <div>
            <h2>Commander roster</h2>
            <p className="muted">
              Mark commanders you have recruited. Tracking is session-only and resets when the window closes.
            </p>
          </div>
          <button
            type="button"
            className="btn btn--small"
            disabled={recruited.length === 0}
            onClick={() => setRecruited([])}
          >
            Clear recruited
          </button>
        </div>

        <div className="roster-controls">
          <label className="field">
            <span>Filter by faction</span>
            <select value={factionFilter} onChange={(event) => setFactionFilter(event.target.value)}>
              <option value="all">All factions</option>
              {factions.map((faction) => (
                <option key={faction.key} value={faction.key}>
                  {faction.label}
                </option>
              ))}
            </select>
          </label>
          <div className="progress-block">
            <div className="progress-head">
              <span>Recruited</span>
              <strong>
                {recruited.length} of {commanders.length}
              </strong>
            </div>
            <div className="progress">
              <div className="progress__fill" style={{ width: `${progress}%` }} />
            </div>
          </div>
        </div>
      </div>

      {error && (
        <div className="notice notice--error" role="alert">
          {error}
        </div>
      )}

      {loading && commanders.length === 0 && (
        <div className="card">
          <p className="muted">Loading roster...</p>
        </div>
      )}

      {commanders.length > 0 && (
        <div className="commander-grid">
          {visible.map((commander) => {
            const isRecruited = recruited.includes(commander.name);
            return (
              <article
                key={commander.name}
                className={`card commander-card ${isRecruited ? "commander-card--recruited" : ""}`}
              >
                <div className="commander-card__head">
                  <div>
                    <h2 className="commander-card__name">{commander.name}</h2>
                    <span className="commander-card__title">{commander.title}</span>
                  </div>
                  <span className="pill pill--info">{commander.faction_label}</span>
                </div>

                <div className="matchup-block">
                  <h3 className="matchup-title">Bonuses</h3>
                  <ul className="notes">
                    {commander.bonuses.map((bonus) => (
                      <li key={bonus}>{bonus}</li>
                    ))}
                  </ul>
                </div>

                <div className="matchup-block">
                  <h3 className="matchup-title">Atlas maps</h3>
                  <div className="tag-list">
                    {commander.atlas_maps.map((map) => (
                      <span key={map} className="tag tag--map">
                        {map}
                      </span>
                    ))}
                  </div>
                </div>

                <p className="muted">{commander.notes}</p>

                <label className="owned-toggle">
                  <input
                    type="checkbox"
                    checked={isRecruited}
                    onChange={() => toggleRecruited(commander.name)}
                  />
                  <span>{isRecruited ? "Recruited" : "Mark recruited"}</span>
                </label>
              </article>
            );
          })}
        </div>
      )}

      {commanders.length > 0 && visible.length === 0 && (
        <div className="card">
          <p className="muted">No commanders match this faction filter.</p>
        </div>
      )}
    </section>
  );
}
