import api from "./api";

export const projectService = {
  async list() {
    const res = await api.get("/projects");
    return res.data.data;
  },
  async get(projectId) {
    const res = await api.get(`/projects/${projectId}`);
    return res.data.data;
  },
  async create(payload) {
    const res = await api.post("/projects", payload);
    return res.data.data;
  },
  async update(projectId, payload) {
    const res = await api.put(`/projects/${projectId}`, payload);
    return res.data.data;
  },
  async remove(projectId) {
    const res = await api.delete(`/projects/${projectId}`);
    return res.data;
  },
  async listMembers(projectId) {
    const res = await api.get(`/projects/${projectId}/members`);
    return res.data.data;
  },
  async addMember(projectId, payload) {
    const res = await api.post(`/projects/${projectId}/members`, payload);
    return res.data.data;
  },
  async removeMember(projectId, userId) {
    const res = await api.delete(`/projects/${projectId}/members/${userId}`);
    return res.data;
  },
};
