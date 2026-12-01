import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, Edit2, Trash2 } from "lucide-react";
import { PriorityBadge, StatusBadge } from "../components/Badges";
import ErrorAlert from "../components/ErrorAlert";
import LoadingSpinner from "../components/LoadingSpinner";
import TaskFormModal from "../components/TaskFormModal";
import { useAuth } from "../context/AuthContext";
import { extractErrorMessage } from "../services/api";
import { projectService } from "../services/projectService";
import { taskService } from "../services/taskService";
import { formatDate, formatDateTime } from "../utils/date";

export default function TaskDetailsPage() {
  const { taskId } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();

  const [task, setTask] = useState(null);
  const [project, setProject] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");

  const [editOpen, setEditOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState("");
  const [updatingStatus, setUpdatingStatus] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const taskData = await taskService.get(taskId);
      setTask(taskData);
      const projectData = await projectService.get(taskData.project_id);
      setProject(projectData);
    } catch (err) {
      setError(extractErrorMessage(err, "Unable to load task details."));
    } finally {
      setLoading(false);
    }
  }, [taskId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleStatusChange = async (newStatus) => {
    setUpdatingStatus(true);
    setError("");
    setFeedback("");
    try {
      const updated = await taskService.patch(taskId, { status: newStatus });
      setTask(updated);
      setFeedback(`Status updated to ${newStatus}.`);
    } catch (err) {
      setError(extractErrorMessage(err, "Unable to update task status."));
    } finally {
      setUpdatingStatus(false);
    }
  };

  const handleEditSubmit = async (payload) => {
    setSaving(true);
    setFormError("");
    try {
      const updated = await taskService.update(taskId, payload);
      setTask(updated);
      setEditOpen(false);
      setFeedback("Task updated successfully.");
    } catch (err) {
      setFormError(extractErrorMessage(err, "Unable to update task."));
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async () => {
    if (!window.confirm(`Delete task "${task.title}"?`)) return;
    setDeleting(true);
    setError("");
    try {
      await taskService.remove(taskId);
      navigate(`/projects/${task.project_id}`, { replace: true });
    } catch (err) {
      setError(extractErrorMessage(err, "Unable to delete task."));
      setDeleting(false);
    }
  };

  if (loading) {
    return <LoadingSpinner label="Loading task details..." />;
  }

  if (!task) {
    return (
      <div>
        <Link to="/tasks" className="btn btn-secondary btn-sm" style={{ marginBottom: 16 }}>
          <ArrowLeft size={16} /> Back to Tasks
        </Link>
        <ErrorAlert message={error || "Task not found"} />
      </div>
    );
  }

  const canUpdate =
    user && (task.created_by === user.id || task.assignee_id === user.id);
  const canDelete =
    user && project && project.owner_id === user.id && task.status === "Todo";

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      <div>
        <Link
          to={`/projects/${task.project_id}`}
          className="btn btn-ghost btn-sm"
          style={{ marginBottom: 8, paddingLeft: 0 }}
        >
          <ArrowLeft size={16} /> Back to {task.project_name || "Project"}
        </Link>

        <div className="page-header" style={{ marginBottom: 0 }}>
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
              <h1 className="page-title">{task.title}</h1>
              <StatusBadge status={task.status} />
              <PriorityBadge priority={task.priority} />
            </div>
            <p className="page-subtitle" style={{ marginTop: 4 }}>
              In project{" "}
              <Link to={`/projects/${task.project_id}`}>
                {task.project_name || `#${task.project_id}`}
              </Link>
            </p>
          </div>

          <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center" }}>
            <select
              className="form-control"
              style={{ width: 150 }}
              value={task.status}
              disabled={updatingStatus}
              onChange={(e) => handleStatusChange(e.target.value)}
              aria-label="Update task status"
            >
              <option value="Todo">Todo</option>
              <option value="In Progress">In Progress</option>
              <option value="Completed">Completed</option>
            </select>

            {canUpdate && (
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => {
                  setFormError("");
                  setEditOpen(true);
                }}
              >
                <Edit2 size={15} /> Edit Task
              </button>
            )}

            {canDelete && (
              <button
                type="button"
                className="btn btn-danger"
                disabled={deleting}
                onClick={handleDelete}
              >
                <Trash2 size={15} /> {deleting ? "Deleting..." : "Delete Task"}
              </button>
            )}
          </div>
        </div>
      </div>

      <ErrorAlert message={feedback} variant="success" onDismiss={() => setFeedback("")} />
      <ErrorAlert message={error} onDismiss={() => setError("")} />

      <div className="grid grid-two">
        <div className="card">
          <h2 style={{ fontSize: "1.05rem", fontWeight: 700, marginBottom: 10 }}>
            Description
          </h2>
          <p style={{ color: task.description ? "var(--text)" : "var(--text-muted)", whiteSpace: "pre-wrap" }}>
            {task.description || "No description provided yet."}
          </p>
        </div>

        <div className="card">
          <h2 style={{ fontSize: "1.05rem", fontWeight: 700, marginBottom: 12 }}>
            Task Metadata
          </h2>
          <dl style={{ display: "grid", gridTemplateColumns: "130px 1fr", rowGap: 10, fontSize: "0.92rem" }}>
            <dt style={{ color: "var(--text-muted)", fontWeight: 600 }}>Creator</dt>
            <dd>
              {task.creator?.name} ({task.creator?.email})
            </dd>

            <dt style={{ color: "var(--text-muted)", fontWeight: 600 }}>Assignee</dt>
            <dd>
              {task.assignee
                ? `${task.assignee.name} (${task.assignee.email})`
                : "Unassigned"}
            </dd>

            <dt style={{ color: "var(--text-muted)", fontWeight: 600 }}>Priority</dt>
            <dd>{task.priority}</dd>

            <dt style={{ color: "var(--text-muted)", fontWeight: 600 }}>Status</dt>
            <dd>{task.status}</dd>

            <dt style={{ color: "var(--text-muted)", fontWeight: 600 }}>Due Date</dt>
            <dd>{formatDate(task.due_date)}</dd>

            <dt style={{ color: "var(--text-muted)", fontWeight: 600 }}>Created</dt>
            <dd>{formatDateTime(task.created_at)}</dd>

            <dt style={{ color: "var(--text-muted)", fontWeight: 600 }}>Updated</dt>
            <dd>{formatDateTime(task.updated_at)}</dd>
          </dl>
        </div>
      </div>

      <TaskFormModal
        isOpen={editOpen}
        onClose={() => setEditOpen(false)}
        onSubmit={handleEditSubmit}
        members={project?.members || []}
        initialData={task}
        submitting={saving}
        serverError={formError}
      />
    </div>
  );
}
