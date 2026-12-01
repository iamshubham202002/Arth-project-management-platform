import { useEffect, useState } from "react";
import Modal from "./Modal";
import ErrorAlert from "./ErrorAlert";

export default function ProjectFormModal({
  isOpen,
  onClose,
  onSubmit,
  initialData = null,
  submitting = false,
  serverError = "",
}) {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [validationError, setValidationError] = useState("");

  useEffect(() => {
    if (isOpen) {
      setName(initialData?.name || "");
      setDescription(initialData?.description || "");
      setValidationError("");
    }
  }, [isOpen, initialData]);

  const handleSubmit = (e) => {
    e.preventDefault();
    const cleanedName = name.trim();
    if (cleanedName.length < 2) {
      setValidationError("Project name must be at least 2 characters.");
      return;
    }
    setValidationError("");
    onSubmit({ name: cleanedName, description: description.trim() });
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={initialData ? "Edit Project" : "Create New Project"}
    >
      <form onSubmit={handleSubmit} noValidate>
        <ErrorAlert message={validationError || serverError} />
        <div className="form-group">
          <label className="form-label" htmlFor="project-name">
            Project Name *
          </label>
          <input
            id="project-name"
            type="text"
            className="form-control"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="e.g., Customer Portal Redesign"
            maxLength={150}
            required
          />
        </div>
        <div className="form-group">
          <label className="form-label" htmlFor="project-description">
            Description
          </label>
          <textarea
            id="project-description"
            className="form-control"
            rows={4}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Briefly describe the project goals and scope..."
            maxLength={2000}
          />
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
              : "Create Project"}
          </button>
        </div>
      </form>
    </Modal>
  );
}
