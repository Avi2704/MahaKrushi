/**
 * MahaKrushi AI – Auth Service (localStorage / Offline)
 *
 * All credentials + profile details are stored in the browser's localStorage.
 * No server, no cloud database required.
 *
 * Storage keys:
 *   mk_users    – JSON array of all registered users with full profile
 *   mk_session  – JSON object of the currently logged-in user
 */

// ─── Types ─────────────────────────────────────────────────────────────────────

export interface AuthError { message: string; }

export interface SignUpOptions {
  mobile: string;
  password: string;
  fullName: string;
  role: 'farmer' | 'equipment_owner' | 'storage_owner';
  preferredLanguage?: string;
  profile?: FarmerProfile | EquipmentOwnerProfile | StorageOwnerProfile;
}

// ── Farmer profile ──────────────────────────────────────────────
export interface FarmerProfile {
  district:          string;
  taluka:            string;
  village:           string;
  land_area_acres:   string;   // e.g. "5.5"
  land_area_unit:    'acres' | 'hectares';
  soil_type:         string;   // Black / Red / Sandy / Loamy / Mixed
  irrigation_type:   string;   // Drip / Sprinkler / Canal / Well / Rainfed
  primary_crops:     string[]; // ['Cotton', 'Soybean', …]
  farming_experience: string;  // years
  owns_tractor:      boolean;
  aadhar_number:     string;   // optional, last 4 digits only for display
  bank_account:      string;   // optional
}

// ── Equipment Owner profile ─────────────────────────────────────
export interface EquipmentOwnerProfile {
  district:           string;
  taluka:             string;
  equipment_types:    string[]; // ['Tractor', 'Harvester', 'Drone', …]
  equipment_count:    string;
  rental_rate_per_day: string;  // ₹ per day
  availability:       string;   // 'available' | 'partially' | 'unavailable'
  service_radius_km:  string;
  contact_address:    string;
  gst_number:         string;   // optional
}

// ── Storage Owner profile ───────────────────────────────────────
export interface StorageOwnerProfile {
  district:         string;
  taluka:           string;
  address:          string;
  storage_type:     string;  // Cold Storage / Warehouse / Silo / Open Yard
  capacity_tonnes:  string;
  available_tonnes: string;
  crops_stored:     string[]; // ['Onion', 'Grapes', …]
  rate_per_tonne:   string;   // ₹ per tonne per month
  facilities:       string[]; // ['Temperature Control', 'Humidity Control', …]
  contact_person:   string;
}

// ── Full stored user ────────────────────────────────────────────
export interface StoredUser {
  id:                 string;
  mobile:             string;
  passhash:           string;
  full_name:          string;
  role:               'farmer' | 'equipment_owner' | 'storage_owner';
  preferred_language: string;
  created_at:         string;
  profile?:           FarmerProfile | EquipmentOwnerProfile | StorageOwnerProfile;
}

export interface SessionUser {
  id:                 string;
  mobile:             string;
  full_name:          string;
  role:               string;
  preferred_language: string;
  profile?:           FarmerProfile | EquipmentOwnerProfile | StorageOwnerProfile;
}

// ─── SHA-256 (Web Crypto – all modern browsers) ────────────────────────────────

async function sha256(text: string): Promise<string> {
  const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text));
  return Array.from(new Uint8Array(buf)).map(b => b.toString(16).padStart(2, '0')).join('');
}

// ─── localStorage helpers ──────────────────────────────────────────────────────

const USERS_KEY   = 'mk_users';
const SESSION_KEY = 'mk_session';

function getUsers(): StoredUser[] {
  try { return JSON.parse(localStorage.getItem(USERS_KEY) || '[]'); } catch { return []; }
}
function saveUsers(users: StoredUser[]) {
  localStorage.setItem(USERS_KEY, JSON.stringify(users));
}

export function getSession(): SessionUser | null {
  try {
    const raw = localStorage.getItem(SESSION_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch { return null; }
}
function saveSession(user: SessionUser) {
  localStorage.setItem(SESSION_KEY, JSON.stringify(user));
}
export function clearSession() {
  localStorage.removeItem(SESSION_KEY);
}

// ─── Seed default test user ────────────────────────────────────────────────────

export async function seedDefaultUsers() {
  const users = getUsers();
  const seeds: Array<{ mobile: string; password: string; full_name: string; role: StoredUser['role']; profile: FarmerProfile }> = [
    {
      mobile:    '9356891389',
      password:  '123456',
      full_name: 'Avishkar Patil',
      role:      'farmer',
      profile: {
        district:           'Pune',
        taluka:             'Haveli',
        village:            'Uruli Kanchan',
        land_area_acres:    '8',
        land_area_unit:     'acres',
        soil_type:          'Black',
        irrigation_type:    'Drip',
        primary_crops:      ['Sugarcane', 'Onion'],
        farming_experience: '10',
        owns_tractor:       true,
        aadhar_number:      '',
        bank_account:       '',
      },
    },
  ];

  let changed = false;
  for (const s of seeds) {
    if (!users.find(u => u.mobile === s.mobile)) {
      users.push({
        id:                 crypto.randomUUID(),
        mobile:             s.mobile,
        passhash:           await sha256(s.password),
        full_name:          s.full_name,
        role:               s.role,
        preferred_language: 'mr',
        created_at:         new Date().toISOString(),
        profile:            s.profile,
      });
      changed = true;
    }
  }
  if (changed) saveUsers(users);
}

// ─── Sign In ───────────────────────────────────────────────────────────────────

export async function signIn(
  mobile: string,
  password: string,
): Promise<{ data: SessionUser | null; error: AuthError | null }> {
  const users = getUsers();
  const user  = users.find(u => u.mobile === mobile.trim());

  if (!user) return { data: null, error: { message: 'Mobile number not registered. Please sign up first.' } };

  const hash = await sha256(password);
  if (hash !== user.passhash) return { data: null, error: { message: 'Incorrect password. Please try again.' } };

  const session: SessionUser = {
    id:                 user.id,
    mobile:             user.mobile,
    full_name:          user.full_name,
    role:               user.role,
    preferred_language: user.preferred_language,
    profile:            user.profile,
  };
  saveSession(session);
  return { data: session, error: null };
}

// ─── Sign Up ───────────────────────────────────────────────────────────────────

export async function signUp({
  mobile, password, fullName, role, preferredLanguage = 'mr', profile,
}: SignUpOptions): Promise<{ data: SessionUser | null; error: AuthError | null }> {
  const users = getUsers();
  if (users.find(u => u.mobile === mobile.trim())) {
    return { data: null, error: { message: 'This mobile number is already registered.' } };
  }

  const newUser: StoredUser = {
    id:                 crypto.randomUUID(),
    mobile:             mobile.trim(),
    passhash:           await sha256(password),
    full_name:          fullName.trim(),
    role,
    preferred_language: preferredLanguage,
    created_at:         new Date().toISOString(),
    profile,
  };
  users.push(newUser);
  saveUsers(users);

  const session: SessionUser = {
    id:                 newUser.id,
    mobile:             newUser.mobile,
    full_name:          newUser.full_name,
    role:               newUser.role,
    preferred_language: newUser.preferred_language,
    profile:            newUser.profile,
  };
  saveSession(session);
  return { data: session, error: null };
}

// ─── Sign Out ──────────────────────────────────────────────────────────────────

export async function signOut(): Promise<{ error: null }> {
  clearSession();
  return { error: null };
}

// ─── Stubs (kept for API client compatibility) ─────────────────────────────────
export const getAccessToken     = (): string | null => null;
export const getRefreshToken    = (): string | null => null;
export const saveTokens         = (_p: any)          => {};
export const clearTokens        = ()                  => clearSession();
export const refreshAccessToken = async (): Promise<string | null> => null;
