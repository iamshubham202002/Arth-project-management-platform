import { Link } from "react-router-dom";
import { Calendar, CheckSquare, Users } from "lucide-react";
import { formatDate } from "../utils/date";

export default function ProjectCard({ project, currentUserId }) {
  const isOwner = project.owner_id === currentUserId;

  return (
    <div className="card" style={{ display: "flex", flexDirection: "column", gap: 12 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 10 }}>
        <Link
          to={`/projects/${project.id}`}
          style={{ fontWeight: 700, fontSize: "1.08rem", color: "var(--text)" }}
        >
          {project.name}
        </Link>
        {isOwner && <span className="badge badge-owner">Owner</span>}
      </div>

      <p
        style={{
          color: "var(--text-muted)",
          fontSize: "0.9rem",
          flex: 1,
          minHeight: 40,
        }}
      >
        {project.description || "No description provided."}
      </p>

      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          gap: 14,
          fontSize: "0.82rem",
          color: "var(--text-muted)",
          borderTop: "1px solid var(--border)",
          paddingTop: 12,
        }}
      >
        <span style={{ display: "inline-flex", alignItems: "center", gap: 5 }}>
          <Users size={14} /> {project.member_count} {project.member_count === 1 ? "member" : "members"}
        </span>
        <span style={{ display: "inline-flex", alignItems: "center", gap: 5 }}>
          <CheckSquare size={14} /> {project.completed_task_count}/{project.task_count} tasks
        </span>
        <span style={{ display: "inline-flex", alignItems: "center", gap: 5 }}>
          <Calendar size={14} /> {formatDate(project.created_at)}
        </span>
      </div>

      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: "0.82rem" }}>
        <span style={{ color: "var(--text-muted)" }}>
          Owner: <strong>{project.owner?.name}</strong>
        </span>
        <Link to={`/projects/${project.id}`} className="btn btn-secondary btn-sm">
          Open Project
        </Link>
      </div>
    </div>
  );
}
