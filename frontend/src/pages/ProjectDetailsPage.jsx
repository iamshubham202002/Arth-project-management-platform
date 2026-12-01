import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, Edit2, Plus, Trash2, UserPlus, X } from "lucide-react";
import ErrorAlert from "../components/ErrorAlert";
import LoadingSpinner from "../components/LoadingSpinner";
import ProjectFormModal from "../components/ProjectFormModal";
import TaskFormModal from "../components/TaskFormModal";
import TaskListSection from "../components/TaskListSection";
import { useAuth } from "../context/AuthContext";
import { useDebounce } from "../hooks/useDebounce";
import { extractErrorMessage } from "../services/api";
import { projectService } from "../services/projectService";
import { taskService } from "../services/taskService";
import { formatDate } from "../utils/date";

export default function ProjectDetailsPage() {
  const { projectId } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();

  const [project, setProject] = useState(null);
  const [loadingProject, setLoadingProject] = useState(true);
  const [pageError, setPageError] = useState("");
  const [feedback, setFeedback] = useState("");

  // Edit / Delete project
  const [editModalOpen, setEditModalOpen] = useState(false);
  const [savingProject, setSavingProject] = useState(false);
  const [projectFormError, setProjectFormError] = useState("");
  const [deletingProject, setDeletingProject] = useState(false);

  // Member management
  const [memberEmail, setMemberEmail] = useState("");
  const [addingMember, setAddingMember] = useState(false);
  const [memberError, setMemberError] = useState("");

  // Tasks state
  const [tasksData, setTasksData] = useState({
    tasks: [],
    current_page: 1,
    total_pages: 1,
    total_records: 0,
  });
  const [loadingTasks, setLoadingTasks] = useState(true);
  const [search, setSearch] = useState("");
  const debouncedSearch = useDebounce(search, 300);
  const [statusFilter, setStatusFilter] = useState("");
  const [priorityFilter, setPriorityFilter] = useState("");
  const [page, setPage] = useState(1);
  const [updatingTaskId, setUpdatingTaskId] = useState(null);
  const [taskActionError, setTaskActionError] = useState("");

  // Create task modal
  const [taskModalOpen, setTaskModalOpen] = useState(false);
  const [creatingTask, setCreatingTask] = useState(false);
  const [taskFormError, setTaskFormError] = useState("");

  const loadProject = useCallback(async () => {
    setLoadingProject(true);
    setPageError("");
    try {
      const data = await projectService.get(projectId);
      setProject(data);
    } catch (err) {
      setPageError(extractErrorMessage(err, "Unable to load project details."));
    } finally {
      setLoadingProject(false);
    }
  }, [projectId]);

  const loadTasks = useCallback(async () => {
    setLoadingTasks(true);
    try {
      const data = await taskService.listByProject(projectId, {
        search: debouncedSearch,
        status: statusFilter,
        priority: priorityFilter,
        page,
        limit: 8,
      });
      setTasksData(data);
    } catch (err) {
      setTaskActionError(extractErrorMessage(err, "Unable to load project tasks."));
    } finally {
      setLoadingTasks(false);
    }
  }, [projectId, debouncedSearch, statusFilter, priorityFilter, page]);

  useEffect(() => {
    loadProject();
  }, [loadProject]);

  useEffect(() => {
    if (project) {
      loadTasks();
    }
  }, [project, loadTasks]);

  const isOwner = Boolean(project && user && project.owner_id === user.id);

  const handleUpdateProject = async (payload) => {
    setSavingProject(true);
    setProjectFormError("");
    try {
      await projectService.update(projectId, payload);
      setEditModalOpen(false);
      setFeedback("Project updated successfully.");
      await loadProject();
    } catch (err) {
      setProjectFormError(extractErrorMessage(err, "Failed to update project."));
    } finally {
      setSavingProject(false);
    }
  };

  const handleDeleteProject = async () => {
    if (!window.confirm(`Delete project "${project.name}" and all its tasks?`)) return;
    setDeletingProject(true);
    setPageError("");
    try {
      await projectService.remove(projectId);
      navigate("/projects", { replace: true });
    } catch (err) {
      setPageError(extractErrorMessage(err, "Failed to delete project."));
      setDeletingProject(false);
    }
  };

  const handleAddMember = async (e) => {
    e.preventDefault();
    const cleaned = memberEmail.trim();
    if (!cleaned || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(cleaned)) {
      setMemberError("Please enter a valid user email address.");
      return;
    }
    setAddingMember(true);
    setMemberError("");
    try {
      await projectService.addMember(projectId, { email: cleaned });
      setMemberEmail("");
      setFeedback("Member added to project.");
      await loadProject();
    } catch (err) {
      setMemberError(extractErrorMessage(err, "Unable to add member."));
    } finally {
      setAddingMember(false);
    }
  };

  const handleRemoveMember = async (memberUserId, memberName) => {
    if (!window.confirm(`Remove ${memberName} from this project?`)) return;
    setMemberError("");
    try {
      await projectService.removeMember(projectId, memberUserId);
      setFeedback(`${memberName} was removed from the project.`);
      await Promise.all([loadProject(), loadTasks()]);
    } catch (err) {
      setMemberError(extractErrorMessage(err, "Unable to remove member."));
    }
  };

  const handleCreateTask = async (payload) => {
    setCreatingTask(true);
    setTaskFormError("");
    try {
      await taskService.create(projectId, payload);
      setTaskModalOpen(false);
      setFeedback("Task created successfully.");
      setPage(1);
      await Promise.all([loadProject(), loadTasks()]);
    } catch (err) {
      setTaskFormError(extractErrorMessage(err, "Failed to create task."));
    } finally {
      setCreatingTask(false);
    }
  };

  const handleStatusChange = async (taskId, newStatus) => {
    setUpdatingTaskId(taskId);
    setTaskActionError("");
    setFeedback("");
    try {
      await taskService.patch(taskId, { status: newStatus });
      setFeedback(`Task status updated to ${newStatus}.`);
      await Promise.all([loadProject(), loadTasks()]);
    } catch (err) {
      setTaskActionError(extractErrorMessage(err, "Unable to update task status."));
    } finally {
      setUpdatingTaskId(null);
    }
  };

  if (loadingProject) {
    return <LoadingSpinner label="Loading project details..." />;
  }

  if (pageError && !project) {
    return (
      <div>
        <Link to="/projects" className="btn btn-secondary btn-sm" style={{ marginBottom: 16 }}>
          <ArrowLeft size={16} /> Back to Projects
        </Link>
        <ErrorAlert message={pageError} />
      </div>
    );
  }

  if (!project) return null;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      <div>
        <Link to="/projects" className="btn btn-ghost btn-sm" style={{ marginBottom: 8, paddingLeft: 0 }}>
          <ArrowLeft size={16} /> Back to Projects
        </Link>
        <div className="page-header" style={{ marginBottom: 0 }}>
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
              <h1 className="page-title">{project.name}</h1>
              {isOwner && <span className="badge badge-owner">Project Owner</span>}
            </div>
            <p className="page-subtitle" style={{ marginTop: 6 }}>
              {project.description || "No description provided."}
            </p>
            <div style={{ fontSize: "0.84rem", color: "var(--text-muted)", marginTop: 8 }}>
              Owner: <strong>{project.owner?.name}</strong> ({project.owner?.email}) · Created{" "}
              {formatDate(project.created_at)}
            </div>
          </div>

          <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => {
                setTaskFormError("");
                setTaskModalOpen(true);
              }}
            >
              <Plus size={16} /> Create Task
            </button>
            {isOwner && (
              <>
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => {
                    setProjectFormError("");
                    setEditModalOpen(true);
                  }}
                >
                  <Edit2 size={15} /> Edit Project
                </button>
                <button
                  type="button"
                  className="btn btn-danger"
                  disabled={deletingProject}
                  onClick={handleDeleteProject}
                >
                  <Trash2 size={15} /> {deletingProject ? "Deleting..." : "Delete"}
                </button>
              </>
            )}
          </div>
        </div>
      </div>

      <ErrorAlert message={feedback} variant="success" onDismiss={() => setFeedback("")} />
      <ErrorAlert message={pageError} onDismiss={() => setPageError("")} />
      <ErrorAlert message={taskActionError} onDismiss={() => setTaskActionError("")} />

      {/* Members Section */}
      <section className="card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12, marginBottom: 14 }}>
          <div>
            <h2 style={{ fontSize: "1.08rem", fontWeight: 700 }}>
              Project Members ({project.members?.length || 0})
            </h2>
            <p style={{ fontSize: "0.84rem", color: "var(--text-muted)" }}>
              Members can view the project, create tasks, and be assigned work.
            </p>
          </div>
          {isOwner && (
            <form
              onSubmit={handleAddMember}
              style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}
              noValidate
            >
              <input
                type="email"
                className="form-control"
                style={{ width: 250 }}
                placeholder="Add member by email..."
                value={memberEmail}
                onChange={(e) => setMemberEmail(e.target.value)}
                aria-label="Member email"
              />
              <button type="submit" className="btn btn-secondary" disabled={addingMember}>
                <UserPlus size={15} /> {addingMember ? "Adding..." : "Add Member"}
              </button>
            </form>
          )}
        </div>

        <ErrorAlert message={memberError} onDismiss={() => setMemberError("")} />

        <div style={{ display: "flex", flexWrap: "wrap", gap: 10 }}>
          {project.members?.map((member) => {
            const memberIsOwner = member.user.id === project.owner_id;
            return (
              <div
                key={member.id}
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  gap: 8,
                  padding: "6px 12px",
                  borderRadius: 999,
                  border: "1px solid var(--border)",
                  background: "var(--surface-subtle)",
                  fontSize: "0.86rem",
                }}
              >
                <span style={{ fontWeight: 600 }}>{member.user.name}</span>
                <span style={{ color: "var(--text-muted)" }}>{member.user.email}</span>
                {memberIsOwner && <span className="badge badge-owner">Owner</span>}
                {isOwner && !memberIsOwner && (
                  <button
                    type="button"
                    className="btn-ghost"
                    style={{ padding: 2, color: "var(--danger)" }}
                    title={`Remove ${member.user.name}`}
                    aria-label={`Remove ${member.user.name}`}
                    onClick={() => handleRemoveMember(member.user.id, member.user.name)}
                  >
                    <X size={15} />
                  </button>
                )}
              </div>
            );
          })}
        </div>
      </section>

      {/* Tasks Section */}
      <section>
        <h2 style={{ fontSize: "1.12rem", fontWeight: 700, marginBottom: 12 }}>
          Project Tasks
        </h2>
        <TaskListSection
          tasks={tasksData.tasks}
          loading={loadingTasks}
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
        />
      </section>

      <ProjectFormModal
        isOpen={editModalOpen}
        onClose={() => setEditModalOpen(false)}
        onSubmit={handleUpdateProject}
        initialData={project}
        submitting={savingProject}
        serverError={projectFormError}
      />

      <TaskFormModal
        isOpen={taskModalOpen}
        onClose={() => setTaskModalOpen(false)}
        onSubmit={handleCreateTask}
        members={project.members || []}
        submitting={creatingTask}
        serverError={taskFormError}
      />
    </div>
  );
}
