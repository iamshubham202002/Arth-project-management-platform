import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { authService } from "../services/authService";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const raw = localStorage.getItem("arth_user");
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  });
  const [token, setToken] = useState(() => localStorage.getItem("arth_access_token"));
  const [initializing, setInitializing] = useState(Boolean(localStorage.getItem("arth_access_token")));

  const clearSession = useCallback(() => {
    localStorage.removeItem("arth_access_token");
    localStorage.removeItem("arth_user");
    setToken(null);
    setUser(null);
  }, []);

  useEffect(() => {
    const handleUnauthorized = () => {
      clearSession();
    };
    window.addEventListener("arth:unauthorized", handleUnauthorized);
    return () => window.removeEventListener("arth:unauthorized", handleUnauthorized);
  }, [clearSession]);

  useEffect(() => {
    let active = true;
    async function verifySession() {
      if (!token) {
        setInitializing(false);
        return;
      }
      try {
        const res = await authService.me();
        if (active && res?.data) {
          setUser(res.data);
          localStorage.setItem("arth_user", JSON.stringify(res.data));
        }
      } catch {
        if (active) {
          clearSession();
        }
      } finally {
        if (active) {
          setInitializing(false);
        }
      }
    }
    verifySession();
    return () => {
      active = false;
    };
  }, [token, clearSession]);

  const login = async (email, password) => {
    const res = await authService.login({ email, password });
    const { access_token, user: userData } = res.data;
    localStorage.setItem("arth_access_token", access_token);
    localStorage.setItem("arth_user", JSON.stringify(userData));
    setToken(access_token);
    setUser(userData);
    return userData;
  };

  const register = async (name, email, password) => {
    const res = await authService.register({ name, email, password });
    return res.data;
  };

  const logout = async () => {
    try {
      if (token) {
        await authService.logout();
      }
    } catch {
      // Even if token already expired or network fails, clear client state
    } finally {
      clearSession();
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated: Boolean(token && user),
        initializing,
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
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}
