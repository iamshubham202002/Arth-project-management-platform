import { useCallback, useEffect, useState } from "react";
import ErrorAlert from "../components/ErrorAlert";
import TaskListSection from "../components/TaskListSection";
import { useDebounce } from "../hooks/useDebounce";
import { extractErrorMessage } from "../services/api";
import { taskService } from "../services/taskService";

export default function MyTasksPage() {
  const [tasksData, setTasksData] = useState({
    tasks: [],
    current_page: 1,
    total_pages: 1,
    total_records: 0,
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");

  const [search, setSearch] = useState("");
  const debouncedSearch = useDebounce(search, 300);
  const [statusFilter, setStatusFilter] = useState("");
  const [priorityFilter, setPriorityFilter] = useState("");
  const [assignedToMe, setAssignedToMe] = useState(false);
  const [page, setPage] = useState(1);
  const [updatingTaskId, setUpdatingTaskId] = useState(null);

  const loadTasks = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await taskService.listAll({
        search: debouncedSearch,
        status: statusFilter,
        priority: priorityFilter,
        assigned_to_me: assignedToMe,
        page,
        limit: 10,
      });
      setTasksData(data);
    } catch (err) {
      setError(extractErrorMessage(err, "Unable to load tasks."));
    } finally {
      setLoading(false);
    }
  }, [debouncedSearch, statusFilter, priorityFilter, assignedToMe, page]);

  useEffect(() => {
    loadTasks();
  }, [loadTasks]);

  const handleStatusChange = async (taskId, newStatus) => {
    setUpdatingTaskId(taskId);
    setError("");
    setFeedback("");
    try {
      await taskService.patch(taskId, { status: newStatus });
      setFeedback(`Task status updated to ${newStatus}.`);
      await loadTasks();
    } catch (err) {
      setError(extractErrorMessage(err, "Unable to update task status."));
    } finally {
      setUpdatingTaskId(null);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Tasks</h1>
          <p className="page-subtitle">
            Search, filter, and update tasks across all projects you belong to.
          </p>
        </div>
      </div>

      <ErrorAlert message={feedback} variant="success" onDismiss={() => setFeedback("")} />
      <ErrorAlert message={error} onDismiss={() => setError("")} />

      <TaskListSection
        tasks={tasksData.tasks}
        loading={loading}
        search={search}
        onSearchChange={(val) => {
          setSearch(val);
          setPage(1);
        }}
        statusFilter={statusFilter}
        onStatusFilterChange={(val) => {
          setStatusFilter(val);
          setPage(1);
        }}
        priorityFilter={priorityFilter}
        onPriorityFilterChange={(val) => {
          setPriorityFilter(val);
          setPage(1);
        }}
        page={tasksData.current_page}
        totalPages={tasksData.total_pages}
        totalRecords={tasksData.total_records}
        onPageChange={setPage}
        onStatusChange={handleStatusChange}
        updatingTaskId={updatingTaskId}
        showProjectColumn
        extraFilterSlot={
          <label
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: 6,
              fontSize: "0.88rem",
              cursor: "pointer",
            }}
          >
            <input
              type="checkbox"
              checked={assignedToMe}
              onChange={(e) => {
                setAssignedToMe(e.target.checked);
                setPage(1);
              }}
            />
            Assigned to me only
          </label>
        }
      />
    </div>
  );
}
