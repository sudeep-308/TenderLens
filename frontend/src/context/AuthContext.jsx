import { createContext, useCallback, useContext, useEffect, useState } from "react";
import {
  api,
  clearStoredSession,
  getStoredToken,
  getStoredUser,
  setStoredSession,
} from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => getStoredUser());
  const [token, setToken] = useState(() => getStoredToken());
  const [loading, setLoading] = useState(Boolean(getStoredToken()));
  const [companies, setCompanies] = useState([]);
  const [activeCompanyId, setActiveCompanyId] = useState(() => {
    const saved = localStorage.getItem("tenderlens_active_company");
    return saved ? Number(saved) : null;
  });

  const refreshCompanies = useCallback(async () => {
    try {
      const res = await api.listCompanies();
      const items = res?.items || [];
      setCompanies(items);
      if (items.length > 0) {
        setActiveCompanyId((prev) => {
          const valid = items.some((c) => c.id === prev);
          const next = valid ? prev : items[0].id;
          localStorage.setItem("tenderlens_active_company", String(next));
          return next;
        });
      } else {
        setActiveCompanyId(null);
      }
    } catch {
      // Ignore if backend is offline or unauthenticated
    }
  }, []);

  useEffect(() => {
    let active = true;
    async function hydrate() {
      if (!token) {
        setLoading(false);
        return;
      }
      try {
        const me = await api.me();
        if (active) {
          setUser(me);
          setStoredSession(token, me);
          await refreshCompanies();
        }
      } catch {
        if (active) {
          clearStoredSession();
          setToken(null);
          setUser(null);
        }
      } finally {
        if (active) setLoading(false);
      }
    }
    hydrate();
    return () => {
      active = false;
    };
  }, [token, refreshCompanies]);

  const login = async (email, password) => {
    const res = await api.login({ email, password });
    setStoredSession(res.access_token, res.user);
    setToken(res.access_token);
    setUser(res.user);
    await refreshCompanies();
    return res.user;
  };

  const register = async (payload) => {
    const res = await api.register(payload);
    setStoredSession(res.access_token, res.user);
    setToken(res.access_token);
    setUser(res.user);
    await refreshCompanies();
    return res.user;
  };

  const logout = () => {
    clearStoredSession();
    setToken(null);
    setUser(null);
    setCompanies([]);
  };

  const selectCompany = (companyId) => {
    const num = Number(companyId);
    setActiveCompanyId(num);
    localStorage.setItem("tenderlens_active_company", String(num));
  };

  const canWrite = user ? ["admin", "bid_manager", "analyst"].includes(user.role) : false;
  const canDelete = user ? ["admin", "bid_manager"].includes(user.role) : false;
  const isAdmin = user?.role === "admin";

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        loading,
        isAuthenticated: Boolean(user && token),
        canWrite,
        canDelete,
        isAdmin,
        companies,
        activeCompanyId,
        selectCompany,
        refreshCompanies,
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
