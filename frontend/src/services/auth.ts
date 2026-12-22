import { apiGet, apiPost } from "./api-client";

export interface User {
  id: string;
  username: string;
  email: string;
  created_at: string;
}

export interface LoginData {
  email: string;
  password: string;
}

export interface RegisterData extends LoginData {
  username: string;
}

export const register = (data: RegisterData) => apiPost<User>("/auth/register", data);

/** On success the API also sets the session cookie. JavaScript can't read it (HttpOnly). */
export const login = (data: LoginData) => apiPost<User>("/auth/login", data);

export const logout = () => apiPost<undefined>("/auth/logout");

export const getMe = (signal?: AbortSignal) => apiGet<User>("/auth/me", signal);
