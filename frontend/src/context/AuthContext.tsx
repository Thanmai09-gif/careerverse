import { createContext, useCallback, useContext, useEffect, useState } from "react";
import type { ReactNode } from "react";
import { fetchMe, fetchMyProfile, loginUser, registerUser } from "../api/auth";
import { TOKEN_STORAGE_KEY } from "../api/client";
import type { StudentProfile, User } from "../types/auth";

interface AuthContextValue {
  user: User | null;
  profile: StudentProfile | null;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (fullName: string, email: string, password: string) => Promise<void>;
  logout: () => void;
  refreshProfile: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [profile, setProfile] = useState<StudentProfile | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const refreshProfile = useCallback(async () => {
    const data = await fetchMyProfile();
    setProfile(data);
  }, []);

  const hydrateSession = useCallback(async () => {
    const token = localStorage.getItem(TOKEN_STORAGE_KEY);
    if (!token) {
      setIsLoading(false);
      return;
    }
    try {
      const [me, prof] = await Promise.all([fetchMe(), fetchMyProfile()]);
      setUser(me);
      setProfile(prof);
    } catch {
      localStorage.removeItem(TOKEN_STORAGE_KEY);
      setUser(null);
      setProfile(null);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void hydrateSession();
  }, [hydrateSession]);

  const login = useCallback(async (email: string, password: string) => {
    const res = await loginUser({ email, password });
    localStorage.setItem(TOKEN_STORAGE_KEY, res.access_token);
    setUser(res.user);
    const prof = await fetchMyProfile();
    setProfile(prof);
  }, []);

  const register = useCallback(async (fullName: string, email: string, password: string) => {
    const res = await registerUser({ full_name: fullName, email, password });
    localStorage.setItem(TOKEN_STORAGE_KEY, res.access_token);
    setUser(res.user);
    const prof = await fetchMyProfile();
    setProfile(prof);
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    setUser(null);
    setProfile(null);
  }, []);

  return (
    <AuthContext.Provider
      value={{ user, profile, isLoading, login, register, logout, refreshProfile }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside <AuthProvider>.");
  return ctx;
}
