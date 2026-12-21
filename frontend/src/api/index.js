import axios from "axios";

const api = axios.create({
  baseURL: "/api",
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status;
    // A wrong password on /login is also 401/403: let the login page show it
    const isLogin = error.config?.url === "/login";
    if (status === 401 && !isLogin) {
      localStorage.removeItem("token");
      window.location.href = "/login";
    } else if (status === 403 && !isLogin && error.response?.data?.detail === "Account blocked") {
      localStorage.removeItem("token");
      window.location.href = "/login?blocked=1";
    }
    return Promise.reject(error);
  },
);

export default api;
