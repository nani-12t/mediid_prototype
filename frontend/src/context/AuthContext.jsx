import React, { createContext, useContext, useEffect, useState } from 'react';
import { request } from '../services/api';

const AuthContext = createContext(null);
const key = 'prototype_token';

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => sessionStorage.getItem(key) || '');
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(Boolean(token));

  function signOut() {
    sessionStorage.removeItem(key);
    setUser(null);
    setToken('');
    setLoading(false);
  }

  useEffect(() => {
    if (!token) return;
    let active = true;
    request('/me', token).then(account => {
      if (active) setUser(account);
    }).catch(() => {
      if (active) signOut();
    }).finally(() => {
      if (active) setLoading(false);
    });
    return () => { active = false; };
  }, [token]);

  async function authenticate(action, values) {
    const result = await request('/auth/' + action, '', { method: 'POST', body: JSON.stringify(values) });
    sessionStorage.setItem(key, result.token);
    setUser(result.user);
    setToken(result.token);
  }

  return <AuthContext.Provider value={{ user, token, loading, authenticate, signOut }}>{children}</AuthContext.Provider>;
}

export const useAuth = () => useContext(AuthContext);
