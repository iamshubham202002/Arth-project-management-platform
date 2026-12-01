import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  CheckCircle2,
  Clock,
  FolderKanban,
  ListTodo,
} from "lucide-react";
import { PriorityBadge, StatusBadge } from "../components/Badges";
import EmptyState from "../components/EmptyState";
import ErrorAlert from "../components/ErrorAlert";
import LoadingSpinner from "../components/LoadingSpinner";
import StatCard from "../components/StatCard";
import { useAuth } from "../context/AuthContext";
import { extractErrorMessage } from "../services/api";
import { dashboardService } from "../services/dashboardService";
import { formatDate } from "../utils/date";

export default function DashboardPage() {
  const { user } = useAuth();
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError("");
      try {
        const data = await dashboardService.getStats();
        if (active) setStats(data);
      } catch (err) {
        if (active) setError(extractErrorMessage(err, "Failed to load dashboard statistics."));
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Welcome back, {user?.name}</h1>
          <p className="page-subtitle">
            Overview of your accessible projects, active work, and task progress.
          </p>
        </div>
        <Link to="/projects" className="btn btn-primary">
          Go to Projects
        </Link>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError("")} />

      {loading ? (
        <LoadingSpinner label="Loading dashboard statistics..." />
      ) : stats ? (
        <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
          <div className="grid grid-stats">
            <StatCard
              label="Total Projects"
              value={stats.total_projects}
              subtitle="Projects you belong to"
              icon={FolderKanban}
              accent="var(--primary)"
            />
            <StatCard
              label="Active Projects"
              value={stats.active_projects}
              subtitle="With pending tasks"
              icon={Activity}
              accent="var(--info)"
            />
            <StatCard
              label="Total Tasks"
              value={stats.total_tasks}
              subtitle="Across accessible projects"
              icon={ListTodo}
              accent="#475569"
            />
            <StatCard
              label="Completed Tasks"
              value={stats.completed_tasks}
              subtitle="Marked Completed"
              icon={CheckCircle2}
              accent="var(--success)"
            />
            <StatCard
              label="Pending Tasks"
              value={stats.pending_tasks}
              subtitle="Todo or In Progress"
              icon={Clock}
              accent="var(--warning)"
            />
          </div>

          <div className="grid grid-two">
            <section className="card">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
                <h2 style={{ fontSize: "1.08rem", fontWeight: 700 }}>Recent Projects</h2>
                <Link to="/projects" style={{ fontSize: "0.86rem" }}>
                  View all
                </Link>
              </div>
              {stats.recent_projects.length === 0 ? (
                <EmptyState
                  title="No projects yet"
                  description="Create your first project to organize tasks and collaborate."
                />
              ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                  {stats.recent_projects.map((p) => (
                    <Link
                      key={p.id}
                      to={`/projects/${p.id}`}
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        alignItems: "center",
                        padding: "10px 12px",
                        border: "1px solid var(--border)",
                        borderRadius: 8,
                        color: "var(--text)",
                      }}
                    >
                      <div>
                        <div style={{ fontWeight: 600 }}>{p.name}</div>
                        <div style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>
                          {p.member_count} members · {p.task_count} tasks
                        </div>
                      </div>
                      <span style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>
                        {formatDate(p.updated_at)}
                      </span>
                    </Link>
                  ))}
                </div>
              )}
            </section>

            <section className="card">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
                <h2 style={{ fontSize: "1.08rem", fontWeight: 700 }}>Recent Tasks</h2>
                <Link to="/tasks" style={{ fontSize: "0.86rem" }}>
                  View all
                </Link>
              </div>
              {stats.recent_tasks.length === 0 ? (
                <EmptyState
                  title="No tasks yet"
                  description="Tasks created across your projects will appear here."
                />
              ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                  {stats.recent_tasks.map((t) => (
                    <Link
                      key={t.id}
                      to={`/tasks/${t.id}`}
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        alignItems: "center",
                        gap: 10,
                        padding: "10px 12px",
                        border: "1px solid var(--border)",
                        borderRadius: 8,
                        color: "var(--text)",
                      }}
                    >
                      <div style={{ minWidth: 0 }}>
                        <div style={{ fontWeight: 600, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                          {t.title}
                        </div>
                        <div style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>
                          {t.project_name} · {t.assignee ? t.assignee.name : "Unassigned"}
                        </div>
                      </div>
                      <div style={{ display: "flex", gap: 6, flexShrink: 0 }}>
                        <PriorityBadge priority={t.priority} />
                        <StatusBadge status={t.status} />
                      </div>
                    </Link>
                  ))}
                </div>
              )}
            </section>
          </div>
        </div>
      ) : null}
    </div>
  );
}
