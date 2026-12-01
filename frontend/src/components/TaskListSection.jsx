import { Link } from "react-router-dom";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { PriorityBadge } from "./Badges";
import EmptyState from "./EmptyState";
import LoadingSpinner from "./LoadingSpinner";
import { formatDate } from "../utils/date";

export default function TaskListSection({
  tasks,
  loading,
  search,
  onSearchChange,
  statusFilter,
  onStatusFilterChange,
  priorityFilter,
  onPriorityFilterChange,
  page,
  totalPages,
  totalRecords,
  onPageChange,
  onStatusChange,
  updatingTaskId,
  showProjectColumn = false,
  emptyTitle = "No tasks found",
  emptyDescription = "Create a task or adjust your search and filters.",
  extraFilterSlot = null,
}) {
  return (
    <div className="card">
      <div className="filters-bar">
        <input
          type="search"
          className="form-control"
          style={{ flex: "1 1 220px", maxWidth: 320 }}
          placeholder="Search tasks by title or description..."
          value={search}
          onChange={(e) => onSearchChange(e.target.value)}
          aria-label="Search tasks"
        />
        <select
          className="form-control"
          style={{ width: "auto", minWidth: 145 }}
          value={statusFilter}
          onChange={(e) => onStatusFilterChange(e.target.value)}
          aria-label="Filter by status"
        >
          <option value="">All Statuses</option>
          <option value="Todo">Todo</option>
          <option value="In Progress">In Progress</option>
          <option value="Completed">Completed</option>
        </select>
        <select
          className="form-control"
          style={{ width: "auto", minWidth: 140 }}
          value={priorityFilter}
          onChange={(e) => onPriorityFilterChange(e.target.value)}
          aria-label="Filter by priority"
        >
          <option value="">All Priorities</option>
          <option value="Low">Low</option>
          <option value="Medium">Medium</option>
          <option value="High">High</option>
        </select>
        {extraFilterSlot}
      </div>

      {loading ? (
        <LoadingSpinner label="Loading tasks..." />
      ) : tasks.length === 0 ? (
        <EmptyState title={emptyTitle} description={emptyDescription} />
      ) : (
        <>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Task</th>
                  {showProjectColumn && <th>Project</th>}
                  <th>Status</th>
                  <th>Priority</th>
                  <th>Assignee</th>
                  <th>Due Date</th>
                  <th style={{ textAlign: "right" }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {tasks.map((task) => (
                  <tr key={task.id}>
                    <td>
                      <Link
                        to={`/tasks/${task.id}`}
                        style={{ fontWeight: 600, color: "var(--text)" }}
                      >
                        {task.title}
                      </Link>
                      {task.description && (
                        <div
                          style={{
                            fontSize: "0.8rem",
                            color: "var(--text-muted)",
                            maxWidth: 320,
                            overflow: "hidden",
                            textOverflow: "ellipsis",
                            whiteSpace: "nowrap",
                          }}
                        >
                          {task.description}
                        </div>
                      )}
                    </td>
                    {showProjectColumn && (
                      <td>
                        <Link to={`/projects/${task.project_id}`}>
                          {task.project_name || `Project #${task.project_id}`}
                        </Link>
                      </td>
                    )}
                    <td>
                      <select
                        className="form-control"
                        style={{ width: 136, padding: "5px 8px", fontSize: "0.84rem" }}
                        value={task.status}
                        disabled={updatingTaskId === task.id}
                        onChange={(e) => onStatusChange(task.id, e.target.value)}
                        aria-label={`Status for ${task.title}`}
                      >
                        <option value="Todo">Todo</option>
                        <option value="In Progress">In Progress</option>
                        <option value="Completed">Completed</option>
                      </select>
                    </td>
                    <td>
                      <PriorityBadge priority={task.priority} />
                    </td>
                    <td>
                      {task.assignee ? (
                        <span>{task.assignee.name}</span>
                      ) : (
                        <span style={{ color: "var(--text-muted)" }}>Unassigned</span>
                      )}
                    </td>
                    <td>{formatDate(task.due_date)}</td>
                    <td style={{ textAlign: "right" }}>
                      <Link to={`/tasks/${task.id}`} className="btn btn-secondary btn-sm">
                        Details
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="pagination">
            <span>
              Showing page <strong>{page}</strong> of <strong>{totalPages}</strong> ({totalRecords}{" "}
              {totalRecords === 1 ? "task" : "tasks"})
            </span>
            <div style={{ display: "flex", gap: 8 }}>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                disabled={page <= 1}
                onClick={() => onPageChange(page - 1)}
              >
                <ChevronLeft size={15} /> Previous
              </button>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                disabled={page >= totalPages}
                onClick={() => onPageChange(page + 1)}
              >
                Next <ChevronRight size={15} />
              </button>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
