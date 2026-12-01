import { useEffect, useState } from "react";
import Modal from "./Modal";
import ErrorAlert from "./ErrorAlert";
import { toDateInputValue } from "../utils/date";

export default function TaskFormModal({
  isOpen,
  onClose,
  onSubmit,
  members = [],
  initialData = null,
  submitting = false,
  serverError = "",
}) {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [assigneeId, setAssigneeId] = useState("");
  const [priority, setPriority] = useState("Medium");
  const [status, setStatus] = useState("Todo");
  const [dueDate, setDueDate] = useState("");
  const [validationError, setValidationError] = useState("");

  useEffect(() => {
    if (isOpen) {
      setTitle(initialData?.title || "");
      setDescription(initialData?.description || "");
      setAssigneeId(initialData?.assignee_id ? String(initialData.assignee_id) : "");
      setPriority(initialData?.priority || "Medium");
      setStatus(initialData?.status || "Todo");
      setDueDate(toDateInputValue(initialData?.due_date));
      setValidationError("");
    }
  }, [isOpen, initialData]);

  const handleSubmit = (e) => {
    e.preventDefault();
    const cleanedTitle = title.trim();
    if (cleanedTitle.length < 2) {
      setValidationError("Task title must be at least 2 characters.");
      return;
    }
    if (dueDate) {
      const parsed = new Date(dueDate);
      if (Number.isNaN(parsed.getTime())) {
        setValidationError("Please provide a valid due date.");
        return;
      }
    }
    setValidationError("");

    const payload = {
      title: cleanedTitle,
      description: description.trim() || null,
      assignee_id: assigneeId ? Number(assigneeId) : null,
      priority,
      due_date: dueDate ? new Date(`${dueDate}T18:00:00Z`).toISOString() : null,
    };
    if (initialData) {
      payload.status = status;
    }
    onSubmit(payload);
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={initialData ? "Edit Task" : "Create Task"}
    >
      <form onSubmit={handleSubmit} noValidate>
        <ErrorAlert message={validationError || serverError} />
        <div className="form-group">
          <label className="form-label" htmlFor="task-title">
            Title *
          </label>
          <input
            id="task-title"
            type="text"
            className="form-control"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="e.g., Implement JWT refresh flow"
            maxLength={200}
            required
          />
        </div>
        <div className="form-group">
          <label className="form-label" htmlFor="task-description">
            Description
          </label>
          <textarea
            id="task-description"
            className="form-control"
            rows={3}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Describe acceptance criteria (required to mark task Completed)..."
            maxLength={4000}
          />
        </div>
        <div className="grid grid-two" style={{ gap: 12 }}>
          <div className="form-group">
            <label className="form-label" htmlFor="task-assignee">
              Assignee
            </label>
            <select
              id="task-assignee"
              className="form-control"
              value={assigneeId}
              onChange={(e) => setAssigneeId(e.target.value)}
            >
              <option value="">Unassigned</option>
              {members.map((m) => (
                <option key={m.user.id} value={m.user.id}>
                  {m.user.name} ({m.user.email})
                </option>
              ))}
            </select>
          </div>
          <div className="form-group">
            <label className="form-label" htmlFor="task-priority">
              Priority
            </label>
            <select
              id="task-priority"
              className="form-control"
              value={priority}
              onChange={(e) => setPriority(e.target.value)}
            >
              <option value="Low">Low</option>
              <option value="Medium">Medium</option>
              <option value="High">High</option>
            </select>
          </div>
        </div>
        <div className="grid grid-two" style={{ gap: 12 }}>
          <div className="form-group">
            <label className="form-label" htmlFor="task-due-date">
              Due Date
            </label>
            <input
              id="task-due-date"
              type="date"
              className="form-control"
              value={dueDate}
              onChange={(e) => setDueDate(e.target.value)}
            />
          </div>
          {initialData && (
            <div className="form-group">
              <label className="form-label" htmlFor="task-status">
                Status
              </label>
              <select
                id="task-status"
                className="form-control"
                value={status}
                onChange={(e) => setStatus(e.target.value)}
              >
                <option value="Todo">Todo</option>
                <option value="In Progress">In Progress</option>
                <option value="Completed">Completed</option>
              </select>
            </div>
          )}
        </div>
        <div style={{ display: "flex", justifyContent: "flex-end", gap: 10, marginTop: 18 }}>
          <button type="button" className="btn btn-secondary" onClick={onClose}>
            Cancel
          </button>
          <button type="submit" className="btn btn-primary" disabled={submitting}>
            {submitting
              ? "Saving..."
              : initialData
              ? "Save Changes"
              : "Create Task"}
          </button>
        </div>
      </form>
    </Modal>
  );
}
