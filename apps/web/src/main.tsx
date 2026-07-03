import React from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  BarChart3,
  FileText,
  GitBranch,
  Globe2,
  ListChecks,
  Network,
  Search,
  Settings
} from "lucide-react";
import "./styles.css";

const navItems = [
  { label: "Dashboard", icon: Activity, active: true },
  { label: "Audit", icon: Search },
  { label: "Graph", icon: Network },
  { label: "Opportunities", icon: ListChecks },
  { label: "Content", icon: FileText },
  { label: "Backlinks", icon: GitBranch },
  { label: "Reports", icon: BarChart3 },
  { label: "Settings", icon: Settings }
];

const metrics = [
  { label: "SEO Health", value: "Not run", tone: "neutral" },
  { label: "Indexed Pages", value: "0", tone: "neutral" },
  { label: "Open Tasks", value: "0", tone: "neutral" },
  { label: "AEO/GEO Score", value: "Not run", tone: "neutral" }
];

function App() {
  return (
    <div className="app-shell">
      <aside className="sidebar" aria-label="Primary navigation">
        <div className="brand">
          <div className="brand-mark">SK</div>
          <div>
            <strong>SEO King</strong>
            <span>Local console</span>
          </div>
        </div>
        <nav>
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <button className={item.active ? "nav-item active" : "nav-item"} key={item.label}>
                <Icon size={18} aria-hidden="true" />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>
      </aside>

      <main className="main-panel">
        <header className="topbar">
          <div>
            <p className="eyebrow">Sprint 1</p>
            <h1>Local SEO Command Center</h1>
          </div>
          <button className="primary-action">
            <Globe2 size={18} aria-hidden="true" />
            New Project
          </button>
        </header>

        <section className="metrics-grid" aria-label="Project metrics">
          {metrics.map((metric) => (
            <article className="metric-card" key={metric.label}>
              <span>{metric.label}</span>
              <strong>{metric.value}</strong>
            </article>
          ))}
        </section>

        <section className="workspace">
          <div className="panel">
            <div className="panel-heading">
              <h2>Next Actions</h2>
              <span>Ready</span>
            </div>
            <div className="task-list">
              <button>
                <span>SEO-21</span>
                Create project intake form
              </button>
              <button>
                <span>SEO-31</span>
                Evaluate crawler approach
              </button>
              <button>
                <span>SEO-14</span>
                Wire SQLite project database
              </button>
            </div>
          </div>

          <div className="panel">
            <div className="panel-heading">
              <h2>System Shape</h2>
              <span>MVP</span>
            </div>
            <dl className="stack-list">
              <div>
                <dt>Frontend</dt>
                <dd>Vite + React + TypeScript</dd>
              </div>
              <div>
                <dt>Backend</dt>
                <dd>FastAPI</dd>
              </div>
              <div>
                <dt>Database</dt>
                <dd>SQLite</dd>
              </div>
              <div>
                <dt>Crawler</dt>
                <dd>Python HTTP first, Playwright later</dd>
              </div>
            </dl>
          </div>
        </section>
      </main>
    </div>
  );
}

createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
