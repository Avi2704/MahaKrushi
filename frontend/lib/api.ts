/**
 * MahaKrushi AI – Centralized API Client
 * Backend API calls for data (weather, mandi, labs, etc.)
 * Auth is now fully local (localStorage) — no JWT needed for public endpoints.
 */

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

// ── Compatibility stubs (auth is local now) ─────────────────────
export const getToken    = async (): Promise<string | null> => null;
export const clearTokens = () => {};

export const getUser = () => {
  if (typeof window === "undefined") return null;
  try {
    const s = localStorage.getItem("mk_session");
    return s ? JSON.parse(s) : null;
  } catch { return null; }
};

export const setUser = (_user: any) => {};

// ── Core fetch wrapper ──────────────────────────────────────────
async function apiFetch<T = any>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string> || {}),
  };

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });

  if (!res.ok) {
    const errData = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(errData.detail || "API error");
  }

  return res.json();
}

// ── Auth API (kept for compatibility, not used for local auth) ──
export const authApi = {
  register: (data: any) =>
    apiFetch("/auth/register", { method: "POST", body: JSON.stringify(data) }),
  login: (mobile: string, password: string) =>
    apiFetch("/auth/login", { method: "POST", body: JSON.stringify({ mobile, password }) }),
  me: () => apiFetch("/auth/me"),
};

// ── Weather API ─────────────────────────────────────────────────
export const weatherApi = {
  getDistrict:    (district: string) => apiFetch(`/weather/${district}`),
  getForecast:    (district: string) => apiFetch(`/weather/${district}/forecast`),
  getAlerts:      (district: string) => apiFetch(`/weather/${district}/alerts`),
  getAllDistricts: ()                 => apiFetch("/weather"),
};

// ── Mandi API ───────────────────────────────────────────────────
export const mandiApi = {
  getPrices: (params?: { crop?: string; district?: string; limit?: number }) => {
    const q = new URLSearchParams(params as any).toString();
    return apiFetch(`/mandi/prices${q ? `?${q}` : ""}`);
  },
  getCropPrices: (crop: string, district?: string) =>
    apiFetch(`/mandi/prices/${crop}${district ? `?district=${district}` : ""}`),
  getTrend: (crop: string, days = 7) => apiFetch(`/mandi/trend/${crop}?days=${days}`),
  getBestMandi: (crop: string, district?: string) =>
    apiFetch(`/mandi/best/${crop}${district ? `?district=${district}` : ""}`),
  getCrops: () => apiFetch("/mandi/crops"),
  getMandis: (district?: string) =>
    apiFetch(`/mandi/mandis${district ? `?district=${district}` : ""}`),
};

// ── Farmer API ──────────────────────────────────────────────────
export const farmerApi = {
  getProfile:    ()        => apiFetch("/farmers/me"),
  createProfile: (data: any) =>
    apiFetch("/farmers/profile", { method: "POST", body: JSON.stringify(data) }),
  updateProfile: (data: any) =>
    apiFetch("/farmers/profile", { method: "PUT", body: JSON.stringify(data) }),
  getDashboard:  ()        => apiFetch("/farmers/dashboard"),
};

// ── Equipment API ───────────────────────────────────────────────
export const equipmentApi = {
  list: (params?: { category?: string; district?: string; max_price?: number; search?: string; lat?: number; lon?: number; limit?: number }) => {
    const q = new URLSearchParams(
      Object.fromEntries(
        Object.entries(params || {})
          .filter(([, v]) => v != null)
          .map(([k, v]) => [k, String(v)])
      )
    ).toString();
    return apiFetch(`/equipment${q ? `?${q}` : ""}`);
  },
  getById:      (id: number)         => apiFetch(`/equipment/${id}`),
  create:       (data: any)          => apiFetch("/equipment",      { method: "POST",   body: JSON.stringify(data) }),
  update:       (id: number, data: any) => apiFetch(`/equipment/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  deactivate:   (id: number)         => apiFetch(`/equipment/${id}`, { method: "DELETE" }),
  inquire:      (id: number, data: any) => apiFetch(`/equipment/${id}/inquire`, { method: "POST", body: JSON.stringify(data) }),
  ownerListings: ()                  => apiFetch("/equipment/owner/listings"),
  nearby:       (lat: number, lon: number, category?: string, limit = 10) =>
    apiFetch(`/equipment/nearby?lat=${lat}&lon=${lon}&limit=${limit}${category ? `&category=${category}` : ""}`),
};

// ── Labs API ────────────────────────────────────────────────────
export const labsApi = {
  list: (params?: { district?: string; lab_type?: string; ownership?: string; search?: string }) => {
    const q = new URLSearchParams(params as any).toString();
    return apiFetch(`/labs${q ? `?${q}` : ""}`);
  },
  getById: (id: number) => apiFetch(`/labs/${id}`),
  nearest: (lat: number, lon: number, lab_type?: string, radius_km = 100) =>
    apiFetch(`/labs/nearest?lat=${lat}&lon=${lon}&radius_km=${radius_km}${lab_type ? `&lab_type=${lab_type}` : ""}`),
};

// ── Storage API ─────────────────────────────────────────────────
export const storageApi = {
  list: (params?: { district?: string; storage_type?: string; crop?: string }) => {
    const q = new URLSearchParams(params as any).toString();
    return apiFetch(`/storage${q ? `?${q}` : ""}`);
  },
  getById: (id: number) => apiFetch(`/storage/${id}`),
  nearest: (lat: number, lon: number, crop?: string, radius_km = 150) =>
    apiFetch(`/storage/nearest?lat=${lat}&lon=${lon}&radius_km=${radius_km}${crop ? `&crop=${crop}` : ""}`),
};

// ── Geography API ───────────────────────────────────────────────
export const geoApi = {
  districts: (region?: string) =>
    apiFetch(`/geo/districts${region ? `?region=${region}` : ""}`),
  talukas: (district_id?: number, district_name?: string) => {
    const q = district_id
      ? `?district_id=${district_id}`
      : district_name
      ? `?district_name=${district_name}`
      : "";
    return apiFetch(`/geo/talukas${q}`);
  },
  villages: (taluka_id?: number, search?: string) => {
    const q = taluka_id ? `?taluka_id=${taluka_id}` : search ? `?search=${search}` : "";
    return apiFetch(`/geo/villages${q}`);
  },
};

// ── Notifications API ───────────────────────────────────────────
export const notificationsApi = {
  list:        (unread_only = false) => apiFetch(`/notifications${unread_only ? "?unread_only=true" : ""}`),
  unreadCount: ()                    => apiFetch("/notifications/unread-count"),
  markRead:    (id: number)          => apiFetch(`/notifications/read/${id}`, { method: "POST" }),
  markAllRead: ()                    => apiFetch("/notifications/read-all",   { method: "POST" }),
};

export default apiFetch;
