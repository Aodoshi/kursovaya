import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { api } from "../shared/api/axios";

export interface CurrentUser {
  id: string;
  login: string;
  full_name: string;
  role: "администратор" | "заведующий" | "куратор";
  department_id?: string | null;
  group_id?: string | null;
}

interface AuthContextValue {
  user: CurrentUser | null;
  loading: boolean;
  login: (login: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<CurrentUser | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem("access_token");
    if (!token) { setLoading(false); return; }
    api.get<CurrentUser>("/api/auth/me")
      .then((response) => setUser(response.data))
      .catch(() => localStorage.removeItem("access_token"))
      .finally(() => setLoading(false));
  }, []);

  async function login(loginName: string, password: string) {
    const response = await api.post<{ access_token: string }>("/api/auth/login", { login: loginName, password });
    localStorage.setItem("access_token", response.data.access_token);
    const me = await api.get<CurrentUser>("/api/auth/me");
    setUser(me.data);
  }

  function logout() {
    localStorage.removeItem("access_token");
    setUser(null);
  }

  return <AuthContext.Provider value={{ user, loading, login, logout }}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth must be used inside AuthProvider");
  return value;
}
