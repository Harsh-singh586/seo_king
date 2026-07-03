import React, { FormEvent, useEffect, useMemo, useState } from "react";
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

type Project = {
  id: number;
  name: string;
  domain: string;
  business_description: string;
  target_locations: string[];
  services: string[];
  competitors: string[];
  created_at: string;
  updated_at: string;
};

type ProjectForm = {
  name: string;
  domain: string;
  business_description: string;
  target_locations: string;
  services: string;
  competitors: string;
};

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

const emptyForm: ProjectForm = {
  name: "",
  domain: "",
  business_description: "",
  target_locations: "",
  services: "",
  competitors: ""
};

function splitTextarea(value: string) {
  return value
    .split("\n")
    .map((item) => item.trim())
    .filter(Boolean);
}

async function fetchProjects() {
  const response = await fetch("/api/projects");
  if (!response.ok) throw new Error("Could not load projects");
  return (await response.json()) as Project[];
}

function App() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [form, setForm] = useState<ProjectForm>(emptyForm);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const metrics = useMemo(
    () => [
      { label: "Projects", value: String(projects.length) },
      { label: "SEO Health", value: "Not run" },
      { label: "Open Tasks", value: "0" },
      { label: "AEO/GEO Score", value: "Not run" }
    ],
    [projects.length]
  );

  useEffect(() => {
    fetchProjects()
      .then((items) => {
        setProjects(items);
        setError(null);
      })
      .catch((caught: unknown) => {
        setError(caught instanceof Error ? caught.message : "Could not load projects");
      })
      .finally(() => setLoading(false));
  }, []);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setError(null);

    try {
      const response = await fetch("/api/projects", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: form.name.trim(),
          domain: form.domain.trim(),
          business_description: form.business_description.trim(),
          target_locations: splitTextarea(form.target_locations),
          services: splitTextarea(form.services),
          competitors: splitTextarea(form.competitors)
        })
      });

      if (!response.ok) throw new Error("Could not save project");

      const project = (await response.json()) as Project;
      setProjects((current) => [project, ...current]);
      setForm(emptyForm);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not save project");
    } finally {
      setSaving(false);
    }
  }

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
          <a className="primary-action" href="#new-project">
            <Globe2 size={18} aria-hidden="true" />
            New Project
          </a>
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
          <div className="panel" id="new-project">
            <div className="panel-heading">
              <h2>New Project</h2>
              <span>SEO-21</span>
            </div>
            <form className="project-form" onSubmit={handleSubmit}>
              <label>
                <span>Project Name</span>
                <input
                  value={form.name}
                  onChange={(event) => setForm({ ...form, name: event.target.value })}
                  placeholder="Acme Roofing SEO"
                  required
                />
              </label>
              <label>
                <span>Domain</span>
                <input
                  value={form.domain}
                  onChange={(event) => setForm({ ...form, domain: event.target.value })}
                  placeholder="https://example.com"
                  required
                />
              </label>
              <label>
                <span>Business Description</span>
                <textarea
                  value={form.business_description}
                  onChange={(event) =>
                    setForm({ ...form, business_description: event.target.value })
                  }
                  placeholder="What the business does, who it serves, and what makes it credible."
                  rows={4}
                />
              </label>
              <div className="form-grid">
                <label>
                  <span>Target Locations</span>
                  <textarea
                    value={form.target_locations}
                    onChange={(event) => setForm({ ...form, target_locations: event.target.value })}
                    placeholder={"New York\nBrooklyn\nQueens"}
                    rows={4}
                  />
                </label>
                <label>
                  <span>Services / Products</span>
                  <textarea
                    value={form.services}
                    onChange={(event) => setForm({ ...form, services: event.target.value })}
                    placeholder={"Emergency roof repair\nFlat roof installation"}
                    rows={4}
                  />
                </label>
              </div>
              <label>
                <span>Competitors</span>
                <textarea
                  value={form.competitors}
                  onChange={(event) => setForm({ ...form, competitors: event.target.value })}
                  placeholder={"competitor-one.com\ncompetitor-two.com"}
                  rows={3}
                />
              </label>
              {error ? <p className="form-error">{error}</p> : null}
              <button className="primary-action form-submit" disabled={saving} type="submit">
                <Globe2 size={18} aria-hidden="true" />
                {saving ? "Saving..." : "Save Project"}
              </button>
            </form>
          </div>

          <div className="panel">
            <div className="panel-heading">
              <h2>Saved Projects</h2>
              <span>{loading ? "Loading" : `${projects.length} total`}</span>
            </div>
            {loading ? <p className="empty-state">Loading local projects...</p> : null}
            {!loading && projects.length === 0 ? (
              <p className="empty-state">No projects yet. Add the first business to begin.</p>
            ) : null}
            <div className="project-list">
              {projects.map((project) => (
                <article className="project-card" key={project.id}>
                  <div>
                    <h3>{project.name}</h3>
                    <a href={project.domain} target="_blank" rel="noreferrer">
                      {project.domain}
                    </a>
                  </div>
                  {project.business_description ? <p>{project.business_description}</p> : null}
                  <dl className="project-meta">
                    <div>
                      <dt>Locations</dt>
                      <dd>{project.target_locations.length || "None"}</dd>
                    </div>
                    <div>
                      <dt>Services</dt>
                      <dd>{project.services.length || "None"}</dd>
                    </div>
                    <div>
                      <dt>Competitors</dt>
                      <dd>{project.competitors.length || "None"}</dd>
                    </div>
                  </dl>
                </article>
              ))}
            </div>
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
