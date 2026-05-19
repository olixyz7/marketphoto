import axios from "axios";

const http = axios.create({ baseURL: "/api/h5", timeout: 60000 });

http.interceptors.request.use((config) => {
  const token = localStorage.getItem("employee_token");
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
      localStorage.removeItem("employee_token");
      localStorage.removeItem("employee_profile");
      if (!location.pathname.includes("/login")) {
        location.href = "/login";
      }
    }
    return Promise.reject(err.response?.data?.message || err.message || "网络错误");
  }
);

export const employeeLogin = (payload) => http.post("/auth/login", payload);
export const employeeLogout = () => http.post("/auth/logout");
export const fetchMe = () => http.get("/me");
export const setDefaultStore = (storeId) => http.post("/stores/default", { store_id: storeId });

export const fetchCategories = () => http.get("/categories");
export const uploadImage = (file) => {
  const form = new FormData();
  form.append("file", file);
  return http.post("/upload", form, { headers: { "Content-Type": "multipart/form-data" } });
};
export const submitApplication = (payload) => http.post("/applications", payload);
export const fetchMyApplications = (params) => http.get("/my-applications", { params });
export const fetchMyApplicationDetail = (id) => http.get(`/my-applications/${id}`);

export function getStoredProfile() {
  try {
    return JSON.parse(localStorage.getItem("employee_profile") || "null");
  } catch {
    return null;
  }
}

export function saveSession({ token, employee }) {
  localStorage.setItem("employee_token", token);
  localStorage.setItem("employee_profile", JSON.stringify(employee));
}

export function clearSession() {
  localStorage.removeItem("employee_token");
  localStorage.removeItem("employee_profile");
}
