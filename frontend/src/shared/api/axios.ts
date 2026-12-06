import axios from "axios";

export const api = axios.create({
  baseURL: "http://localhost:8000",
  timeout: 10000,
  headers: { "Content-Type": "application/json" },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("access_token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error: unknown) => {
    if (axios.isAxiosError(error)) {
      const detail = error.response?.data?.detail;
      return Promise.reject(
        new Error(
          typeof detail === "string" ? detail : "Не удалось выполнить запрос",
        ),
      );
    }
    return Promise.reject(
      error instanceof Error ? error : new Error("Неизвестная ошибка"),
    );
  },
);
