import api from "./api";

export const taskService = {
  async listAll(params = {}) {
    const cleaned = Object.fromEntries(
      Object.entries(params).filter(
        ([, val]) => val !== "" && val !== null && val !== undefined && val !== false
      )
    );
    const res = await api.get("/tasks", { params: cleaned });
    return res.data.data;
  },
  async listByProject(projectId, params = {}) {
    const cleaned = Object.fromEntries(
      Object.entries(params).filter(
        ([, val]) => val !== "" && val !== null && val !== undefined && val !== false
      )
    );
    const res = await api.get(`/projects/${projectId}/tasks`, { params: cleaned });
    return res.data.data;
  },
  async get(taskId) {
    const res = await api.get(`/tasks/${taskId}`);
    return res.data.data;
  },
  async create(projectId, payload) {
    const res = await api.post(`/projects/${projectId}/tasks`, payload);
    return res.data.data;
  },
  async update(taskId, payload) {
    const res = await api.put(`/tasks/${taskId}`, payload);
    return res.data.data;
  },
  async patch(taskId, payload) {
    const res = await api.patch(`/tasks/${taskId}`, payload);
    return res.data.data;
  },
  async remove(taskId) {
    const res = await api.delete(`/tasks/${taskId}`);
    return res.data;
  },
};
