import { useCallback, useEffect, useState } from "react";
import { Plus } from "lucide-react";
import EmptyState from "../components/EmptyState";
import ErrorAlert from "../components/ErrorAlert";
import LoadingSpinner from "../components/LoadingSpinner";
import ProjectCard from "../components/ProjectCard";
import ProjectFormModal from "../components/ProjectFormModal";
import { useAuth } from "../context/AuthContext";
import { extractErrorMessage } from "../services/api";
import { projectService } from "../services/projectService";

export default function ProjectsPage() {
  const { user } = useAuth();
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");

  const [modalOpen, setModalOpen] = useState(false);
  const [creating, setCreating] = useState(false);
  const [formError, setFormError] = useState("");

  const loadProjects = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const list = await projectService.list();
      setProjects(list);
    } catch (err) {
      setError(extractErrorMessage(err, "Unable to fetch projects."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadProjects();
  }, [loadProjects]);

  const handleCreateProject = async (payload) => {
    setCreating(true);
    setFormError("");
    try {
      await projectService.create(payload);
      setModalOpen(false);
      setFeedback("Project created successfully.");
      await loadProjects();
    } catch (err) {
      setFormError(extractErrorMessage(err, "Failed to create project."));
    } finally {
      setCreating(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Projects</h1>
          <p className="page-subtitle">
            Projects where you are the owner or an invited member.
          </p>
        </div>
        <button
          type="button"
          className="btn btn-primary"
          onClick={() => {
            setFormError("");
            setModalOpen(true);
          }}
        >
          <Plus size={18} /> Create Project
        </button>
      </div>

      <ErrorAlert message={feedback} variant="success" onDismiss={() => setFeedback("")} />
      <ErrorAlert message={error} onDismiss={() => setError("")} />

      {loading ? (
        <LoadingSpinner label="Loading projects..." />
      ) : projects.length === 0 ? (
        <EmptyState
          title="No projects available"
          description="You do not belong to any projects yet. Create one to get started."
          action={
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => setModalOpen(true)}
            >
              <Plus size={16} /> Create Project
            </button>
          }
        />
      ) : (
        <div className="grid grid-cards">
          {projects.map((project) => (
            <ProjectCard
              key={project.id}
              project={project}
              currentUserId={user?.id}
            />
          ))}
        </div>
      )}

      <ProjectFormModal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        onSubmit={handleCreateProject}
        submitting={creating}
        serverError={formError}
      />
    </div>
  );
}
