import axios from "axios";

const http = axios.create({ baseURL: "/api", timeout: 60000 });

http.interceptors.request.use((config) => {
  const token = localStorage.getItem("admin_token");
  if (token) config.headers.Authorization = `Token ${token}`;
  return config;
});

http.interceptors.response.use(
  (res) => {
    const body = res.data;
    if (body.code !== 0) {
      return Promise.reject(new Error(body.message || "请求失败"));
    }
    return body.data;
  },
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem("admin_token");
      if (!location.pathname.includes("/login")) location.href = "/login";
    }
    const message = err.response?.data?.message || err.message || "网络错误";
    return Promise.reject(new Error(message));
  }
);

export const login = (username, password) =>
  http.post("/admin/auth/login", { username, password });

export const listApplications = (params) => http.get("/admin/applications/", { params });
export const getApplication = (id) => http.get(`/admin/applications/${id}/`);
export const approveApplication = (id) => http.post(`/admin/applications/${id}/approve/`);
export const rejectApplication = (id, reason) =>
  http.post(`/admin/applications/${id}/reject/`, { reason });
export const regenerateApplication = (id) =>
  http.post(`/admin/applications/${id}/regenerate/`);
export const regenerateApplicationSku = (applicationId, skuId, data) =>
  http.post(`/admin/applications/${applicationId}/skus/${skuId}/regenerate/`, data || {});

export const listGenerations = (params) => http.get("/admin/generations/", { params });

export const listCategories = () => http.get("/admin/categories/");
export const createCategory = (data) => http.post("/admin/categories/", data);
export const updateCategory = (id, data) => http.put(`/admin/categories/${id}/`, data);
export const deleteCategory = (id) => http.delete(`/admin/categories/${id}/`);

export const listPromptTemplates = () => http.get("/admin/prompt-templates/");
export const createPromptTemplate = (data) => http.post("/admin/prompt-templates/", data);
export const updatePromptTemplate = (id, data) =>
  http.put(`/admin/prompt-templates/${id}/`, data);
export const deletePromptTemplate = (id) => http.delete(`/admin/prompt-templates/${id}/`);

export const listSystemConfigs = () => http.get("/admin/system-configs/");
export const createSystemConfig = (data) => http.post("/admin/system-configs/", data);
export const updateSystemConfig = (key, data) =>
  http.patch(`/admin/system-configs/${encodeURIComponent(key)}/`, data);
export const deleteSystemConfig = (key) =>
  http.delete(`/admin/system-configs/${encodeURIComponent(key)}/`);

export const listStores = (params) => http.get("/admin/stores/", { params });
export const createStore = (data) => http.post("/admin/stores/", data);
export const updateStore = (id, data) => http.put(`/admin/stores/${id}/`, data);
export const deleteStore = (id) => http.delete(`/admin/stores/${id}/`);

export const listEmployees = (params) => http.get("/admin/employees/", { params });
export const getEmployee = (id) => http.get(`/admin/employees/${id}/`);
export const createEmployee = (data) => http.post("/admin/employees/", data);
export const updateEmployee = (id, data) => http.put(`/admin/employees/${id}/`, data);
export const deleteEmployee = (id) => http.delete(`/admin/employees/${id}/`);
export const resetEmployeePassword = (id, password) =>
  http.post(`/admin/employees/${id}/reset_password/`, { password });

export const mediaUrl = (url) => {
  if (!url) return "";
  if (url.startsWith("http")) return url;
  return url.startsWith("/") ? url : `/${url}`;
};
