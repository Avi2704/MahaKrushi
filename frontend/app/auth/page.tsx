'use client';
import { useState, useEffect, useRef } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { signIn, signUp } from '@/services/auth';
import type { FarmerProfile, EquipmentOwnerProfile, StorageOwnerProfile } from '@/services/auth';
import { useAuth } from '@/lib/AuthContext';

// ─── Static data ────────────────────────────────────────────────────────────────
const MH_DISTRICTS = [
  'Ahmednagar','Akola','Amravati','Aurangabad','Beed','Bhandara','Buldhana',
  'Chandrapur','Dhule','Gadchiroli','Gondia','Hingoli','Jalgaon','Jalna',
  'Kolhapur','Latur','Mumbai City','Mumbai Suburban','Nagpur','Nanded',
  'Nandurbar','Nashik','Osmanabad','Palghar','Parbhani','Pune','Raigad',
  'Ratnagiri','Sangli','Satara','Sindhudurg','Solapur','Thane','Wardha',
  'Washim','Yavatmal',
];

const CROPS = [
  'Cotton','Soybean','Sugarcane','Onion','Wheat','Jowar','Bajra','Tur (Pigeon Pea)',
  'Gram (Chana)','Grapes','Pomegranate','Banana','Orange','Mango','Tomato',
  'Potato','Rice','Maize','Turmeric','Ginger',
];

const SOIL_TYPES = ['Black (Regur)','Red','Sandy','Loamy','Laterite','Mixed'];
const IRRIGATION_TYPES = ['Drip','Sprinkler','Canal / River','Open Well / Borewell','Rainfed (No irrigation)'];
const EQUIPMENT_TYPES = ['Tractor','Power Tiller','Harvester / Combine','Thresher','Drone (Sprayer)','Rotavator','Plough','Seed Drill'];
const STORAGE_TYPES = ['Cold Storage','Warehouse','Grain Silo','Open Yard / Godown','Onion Chal'];
const STORAGE_CROPS = ['Onion','Potato','Grapes','Pomegranate','Wheat','Rice','Tomato','Orange','Mango','Other'];
const FACILITIES = ['Temperature Control','Humidity Control','24×7 Security','Fire Safety','Loading Dock','Fumigation'];

// ─── Shared input styles ─────────────────────────────────────────────────────────
const inp: React.CSSProperties = {
  background: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.12)',
  color: 'white', padding: '0.65rem 0.85rem', width: '100%', borderRadius: '0.5rem',
  outline: 'none', fontSize: '0.875rem', boxSizing: 'border-box', transition: 'border-color 0.2s',
};
const sel: React.CSSProperties = { ...inp, cursor: 'pointer' };
const lbl: React.CSSProperties = {
  fontSize: '0.75rem', color: '#9ca3af', display: 'block', marginBottom: '0.3rem', fontWeight: 500,
};
const row2: React.CSSProperties = { display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.75rem' };

// ─── MultiSelect pill component ──────────────────────────────────────────────────
function MultiSelect({
  label, options, selected, onChange, color = '#22c55e',
}: { label: string; options: string[]; selected: string[]; onChange: (v: string[]) => void; color?: string }) {
  const toggle = (v: string) =>
    onChange(selected.includes(v) ? selected.filter(x => x !== v) : [...selected, v]);
  return (
    <div>
      <label style={lbl}>{label}</label>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.4rem' }}>
        {options.map(o => (
          <button key={o} type="button" onClick={() => toggle(o)} style={{
            padding: '0.3rem 0.7rem', borderRadius: '9999px', fontSize: '0.75rem', cursor: 'pointer',
            border: `1px solid ${selected.includes(o) ? color : 'rgba(255,255,255,0.12)'}`,
            background: selected.includes(o) ? `${color}22` : 'transparent',
            color: selected.includes(o) ? color : '#6b7280', transition: 'all 0.15s',
          }}>{o}</button>
        ))}
      </div>
    </div>
  );
}

// ─── Step indicator ──────────────────────────────────────────────────────────────
function StepDots({ step, total }: { step: number; total: number }) {
  return (
    <div style={{ display: 'flex', justifyContent: 'center', gap: '0.5rem', marginBottom: '1.5rem' }}>
      {Array.from({ length: total }).map((_, i) => (
        <div key={i} style={{
          width: i === step - 1 ? '24px' : '8px', height: '8px', borderRadius: '9999px',
          background: i < step ? '#22c55e' : 'rgba(255,255,255,0.12)', transition: 'all 0.3s',
        }} />
      ))}
    </div>
  );
}

// ─── Main Auth Page ──────────────────────────────────────────────────────────────
export default function AuthPage() {
  const { user, loading: authLoading, syncUser } = useAuth();
  const router = useRouter();
  const redirected = useRef(false);

  useEffect(() => {
    if (!authLoading && user && !redirected.current) {
      redirected.current = true;
      router.replace('/dashboard');
    }
  }, [authLoading, user]);

  const [mode, setMode]   = useState<'login' | 'register'>('login');
  const [step, setStep]   = useState(1);             // 1 = basic, 2 = profile details
  const [role, setRole]   = useState<'farmer' | 'equipment_owner' | 'storage_owner'>('farmer');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  // ── Step 1 fields ──────────────────────────────────────────────
  const [basic, setBasic] = useState({ mobile: '', password: '', confirm_password: '', full_name: '' });
  const upd = (k: keyof typeof basic) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setBasic(b => ({ ...b, [k]: e.target.value }));

  // ── Step 2 – Farmer profile ────────────────────────────────────
  const [farmer, setFarmer] = useState<FarmerProfile>({
    district: '', taluka: '', village: '', land_area_acres: '', land_area_unit: 'acres',
    soil_type: '', irrigation_type: '', primary_crops: [], farming_experience: '',
    owns_tractor: false, aadhar_number: '', bank_account: '',
  });
  const uf = (k: keyof FarmerProfile) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setFarmer(f => ({ ...f, [k]: e.target.value }));

  // ── Step 2 – Equipment Owner profile ──────────────────────────
  const [equip, setEquip] = useState<EquipmentOwnerProfile>({
    district: '', taluka: '', equipment_types: [], equipment_count: '',
    rental_rate_per_day: '', availability: 'available', service_radius_km: '',
    contact_address: '', gst_number: '',
  });
  const ue = (k: keyof EquipmentOwnerProfile) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setEquip(q => ({ ...q, [k]: e.target.value }));

  // ── Step 2 – Storage Owner profile ────────────────────────────
  const [storage, setStorage] = useState<StorageOwnerProfile>({
    district: '', taluka: '', address: '', storage_type: '', capacity_tonnes: '',
    available_tonnes: '', crops_stored: [], rate_per_tonne: '', facilities: [], contact_person: '',
  });
  const us = (k: keyof StorageOwnerProfile) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setStorage(s => ({ ...s, [k]: e.target.value }));

  // ── Validate step 1 ────────────────────────────────────────────
  const validateStep1 = (): string | null => {
    if (!basic.mobile.trim() || !/^\d{10}$/.test(basic.mobile.trim())) return 'Enter a valid 10-digit mobile number.';
    if (!basic.password || basic.password.length < 6) return 'Password must be at least 6 characters.';
    if (mode === 'register') {
      if (basic.password !== basic.confirm_password) return 'Passwords do not match.';
      if (!basic.full_name.trim()) return 'Full name is required.';
    }
    return null;
  };

  // ── Mode switch ────────────────────────────────────────────────
  const switchMode = (m: 'login' | 'register') => { setMode(m); setStep(1); setError(''); };

  // ── Login submit ───────────────────────────────────────────────
  const handleLogin = async () => {
    setError('');
    const err = validateStep1();
    if (err) { setError(err); return; }
    setLoading(true);
    try {
      const { error: authError } = await signIn(basic.mobile.trim(), basic.password);
      if (authError) { setError(authError.message); return; }
      syncUser();
      window.location.href = '/dashboard';
    } finally { setLoading(false); }
  };

  // ── Register step 1 → 2 ───────────────────────────────────────
  const handleNext = () => {
    setError('');
    const err = validateStep1();
    if (err) { setError(err); return; }
    setStep(2);
  };

  // ── Register final submit ──────────────────────────────────────
  const handleRegister = async () => {
    setError('');
    // At least district required for profile
    const profile =
      role === 'farmer'          ? farmer :
      role === 'equipment_owner' ? equip  : storage;
    if (!(profile as any).district) { setError('Please select your district.'); return; }

    setLoading(true);
    try {
      const { error: authError } = await signUp({
        mobile:           basic.mobile.trim(),
        password:         basic.password,
        fullName:         basic.full_name.trim(),
        role,
        preferredLanguage: 'mr',
        profile,
      });
      if (authError) { setError(authError.message); return; }
      syncUser();
      window.location.href = '/dashboard';
    } finally { setLoading(false); }
  };

  if (authLoading) return (
    <div style={{ minHeight: '100vh', background: '#0a0f0a', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
      <div style={{ textAlign: 'center' }}>
        <div style={{ fontSize: '2.5rem', marginBottom: '1rem' }}>🌾</div>
        <div style={{ width: '32px', height: '32px', borderRadius: '50%', border: '3px solid rgba(34,197,94,0.2)', borderTopColor: '#22c55e', animation: 'spin 0.8s linear infinite', margin: '0 auto' }} />
        <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>
      </div>
    </div>
  );
  if (user) return null;

  const totalSteps = mode === 'register' ? 2 : 1;

  return (
    <div style={{
      minHeight: '100vh',
      background: 'radial-gradient(ellipse at 20% 20%, #0d260d 0%, #0a0f0a 60%), radial-gradient(ellipse at 80% 80%, #1a2f0a 0%, transparent 50%)',
      display: 'flex', alignItems: 'flex-start', justifyContent: 'center',
      padding: '2rem 1rem', overflowY: 'auto',
    }}>
      <div style={{ width: '100%', maxWidth: '520px', paddingBottom: '3rem' }}>

        {/* ── Logo ── */}
        <div style={{ textAlign: 'center', marginBottom: '1.5rem', paddingTop: '1rem' }}>
          <div style={{ fontSize: '3rem', marginBottom: '0.4rem' }}>🌾</div>
          <div style={{ fontSize: '1.6rem', fontWeight: 900, background: 'linear-gradient(135deg,#22c55e,#f59e0b)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent' }}>
            MahaKrushi AI
          </div>
          <div style={{ color: '#6b7280', fontSize: '0.8rem', marginTop: '0.2rem' }}>महाराष्ट्र स्मार्ट शेती प्लॅटफॉर्म</div>
        </div>

        {/* ── Card ── */}
        <div style={{
          background: 'rgba(13,26,14,0.97)', border: '1px solid rgba(34,197,94,0.2)',
          borderRadius: '1rem', padding: '1.75rem', backdropFilter: 'blur(16px)',
          boxShadow: '0 25px 50px rgba(0,0,0,0.6)',
        }}>

          {/* ── Tab toggle ── */}
          <div style={{ display: 'flex', background: 'rgba(255,255,255,0.04)', borderRadius: '0.5rem', padding: '0.2rem', marginBottom: '1.5rem' }}>
            {(['login', 'register'] as const).map(m => (
              <button key={m} onClick={() => switchMode(m)} style={{
                flex: 1, padding: '0.55rem', border: 'none', borderRadius: '0.4rem',
                background: mode === m ? '#22c55e' : 'transparent',
                color: mode === m ? 'white' : '#9ca3af',
                fontWeight: 600, cursor: 'pointer', transition: 'all 0.2s', fontSize: '0.875rem',
              }}>
                {m === 'login' ? '🔑 Login' : '✍️ Register'}
              </button>
            ))}
          </div>

          {/* ── Step dots (register only) ── */}
          {mode === 'register' && <StepDots step={step} total={totalSteps} />}

          {/* ═══════════════════════════════════════════════════════
              STEP 1 – Basic info (both login & register)
          ══════════════════════════════════════════════════════════ */}
          {(mode === 'login' || (mode === 'register' && step === 1)) && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.9rem' }}>

              {mode === 'register' && (
                <>
                  {/* ── Account type ── */}
                  <div>
                    <label style={lbl}>Account Type</label>
                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '0.4rem' }}>
                      {[
                        { value: 'farmer',           icon: '👨‍🌾', label: 'Farmer',        sub: 'शेतकरी' },
                        { value: 'equipment_owner',  icon: '🚜', label: 'Equipment',     sub: 'यंत्र मालक' },
                        { value: 'storage_owner',    icon: '❄️', label: 'Storage',       sub: 'साठवण मालक' },
                      ].map(r => (
                        <button key={r.value} type="button" onClick={() => setRole(r.value as typeof role)} style={{
                          padding: '0.65rem 0.2rem', borderRadius: '0.5rem', textAlign: 'center',
                          border: `1px solid ${role === r.value ? 'rgba(34,197,94,0.5)' : 'rgba(255,255,255,0.1)'}`,
                          background: role === r.value ? 'rgba(34,197,94,0.12)' : 'transparent',
                          color: role === r.value ? '#22c55e' : '#9ca3af',
                          cursor: 'pointer', transition: 'all 0.2s',
                        }}>
                          <div style={{ fontSize: '1.4rem', marginBottom: '0.15rem' }}>{r.icon}</div>
                          <div style={{ fontSize: '0.7rem', fontWeight: 700 }}>{r.label}</div>
                          <div style={{ fontSize: '0.6rem', color: role === r.value ? '#16a34a' : '#4b5563' }}>{r.sub}</div>
                        </button>
                      ))}
                    </div>
                  </div>

                  {/* Full name */}
                  <div>
                    <label style={lbl}>Full Name *</label>
                    <input style={inp} value={basic.full_name} onChange={upd('full_name')} placeholder="Ramesh Patil" autoComplete="name" />
                  </div>
                </>
              )}

              {/* Mobile */}
              <div>
                <label style={lbl}>Mobile Number *</label>
                <input style={inp} value={basic.mobile} onChange={upd('mobile')} type="tel" placeholder="9876543210" autoComplete="tel" maxLength={10} />
              </div>

              {/* Password */}
              <div>
                <label style={lbl}>Password * {mode === 'register' && <span style={{ color: '#4b5563', fontWeight: 400 }}>(min. 6 characters)</span>}</label>
                <input style={inp} value={basic.password} onChange={upd('password')} type="password" placeholder="••••••••" autoComplete={mode === 'login' ? 'current-password' : 'new-password'} />
              </div>

              {/* Confirm password (register only) */}
              {mode === 'register' && (
                <div>
                  <label style={lbl}>Confirm Password *</label>
                  <input style={inp} value={basic.confirm_password} onChange={upd('confirm_password')} type="password" placeholder="••••••••" autoComplete="new-password" />
                </div>
              )}

              {error && <ErrorBox msg={error} />}

              {/* Action button */}
              <SubmitBtn
                loading={loading}
                label={mode === 'login' ? '🔑 Login' : 'Next →'}
                onClick={mode === 'login' ? handleLogin : handleNext}
              />
            </div>
          )}

          {/* ═══════════════════════════════════════════════════════
              STEP 2 – Role-specific profile details
          ══════════════════════════════════════════════════════════ */}
          {mode === 'register' && step === 2 && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>

              {/* ── FARMER PROFILE ── */}
              {role === 'farmer' && (
                <>
                  <SectionTitle icon="📍" text="Farm Location" />
                  <div style={row2}>
                    <div>
                      <label style={lbl}>District *</label>
                      <select style={sel} value={farmer.district} onChange={uf('district')}>
                        <option value="">Select District</option>
                        {MH_DISTRICTS.map(d => <option key={d} value={d}>{d}</option>)}
                      </select>
                    </div>
                    <div>
                      <label style={lbl}>Taluka</label>
                      <input style={inp} value={farmer.taluka} onChange={uf('taluka')} placeholder="e.g. Haveli" />
                    </div>
                  </div>
                  <div>
                    <label style={lbl}>Village / Gaon</label>
                    <input style={inp} value={farmer.village} onChange={uf('village')} placeholder="e.g. Uruli Kanchan" />
                  </div>

                  <SectionTitle icon="🌾" text="Farm Details" />
                  <div style={row2}>
                    <div>
                      <label style={lbl}>Land Area *</label>
                      <input style={inp} value={farmer.land_area_acres} onChange={uf('land_area_acres')} placeholder="e.g. 5.5" type="number" min="0" step="0.5" />
                    </div>
                    <div>
                      <label style={lbl}>Unit</label>
                      <select style={sel} value={farmer.land_area_unit} onChange={e => setFarmer(f => ({ ...f, land_area_unit: e.target.value as any }))}>
                        <option value="acres">Acres (एकर)</option>
                        <option value="hectares">Hectares (हेक्टर)</option>
                      </select>
                    </div>
                  </div>
                  <div style={row2}>
                    <div>
                      <label style={lbl}>Soil Type</label>
                      <select style={sel} value={farmer.soil_type} onChange={uf('soil_type')}>
                        <option value="">Select soil type</option>
                        {SOIL_TYPES.map(t => <option key={t} value={t}>{t}</option>)}
                      </select>
                    </div>
                    <div>
                      <label style={lbl}>Irrigation Type</label>
                      <select style={sel} value={farmer.irrigation_type} onChange={uf('irrigation_type')}>
                        <option value="">Select irrigation</option>
                        {IRRIGATION_TYPES.map(t => <option key={t} value={t}>{t}</option>)}
                      </select>
                    </div>
                  </div>
                  <div style={row2}>
                    <div>
                      <label style={lbl}>Farming Experience (years)</label>
                      <input style={inp} value={farmer.farming_experience} onChange={uf('farming_experience')} placeholder="e.g. 10" type="number" min="0" />
                    </div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', paddingTop: '1.4rem' }}>
                      <input
                        type="checkbox" id="owns_tractor"
                        checked={farmer.owns_tractor}
                        onChange={e => setFarmer(f => ({ ...f, owns_tractor: e.target.checked }))}
                        style={{ width: '1rem', height: '1rem', accentColor: '#22c55e', cursor: 'pointer' }}
                      />
                      <label htmlFor="owns_tractor" style={{ ...lbl, marginBottom: 0, cursor: 'pointer' }}>🚜 Owns Tractor?</label>
                    </div>
                  </div>

                  <MultiSelect label="Primary Crops (select all that apply)" options={CROPS} selected={farmer.primary_crops} onChange={v => setFarmer(f => ({ ...f, primary_crops: v }))} />

                  <SectionTitle icon="🪪" text="Optional Identity Details" />
                  <div style={row2}>
                    <div>
                      <label style={lbl}>Aadhaar (last 4 digits)</label>
                      <input style={inp} value={farmer.aadhar_number} onChange={uf('aadhar_number')} placeholder="XXXX" maxLength={4} />
                    </div>
                    <div>
                      <label style={lbl}>Bank Account No.</label>
                      <input style={inp} value={farmer.bank_account} onChange={uf('bank_account')} placeholder="Optional" />
                    </div>
                  </div>
                </>
              )}

              {/* ── EQUIPMENT OWNER PROFILE ── */}
              {role === 'equipment_owner' && (
                <>
                  <SectionTitle icon="📍" text="Location" />
                  <div style={row2}>
                    <div>
                      <label style={lbl}>District *</label>
                      <select style={sel} value={equip.district} onChange={ue('district')}>
                        <option value="">Select District</option>
                        {MH_DISTRICTS.map(d => <option key={d} value={d}>{d}</option>)}
                      </select>
                    </div>
                    <div>
                      <label style={lbl}>Taluka</label>
                      <input style={inp} value={equip.taluka} onChange={ue('taluka')} placeholder="e.g. Sangamner" />
                    </div>
                  </div>
                  <div>
                    <label style={lbl}>Full Address</label>
                    <input style={inp} value={equip.contact_address} onChange={ue('contact_address')} placeholder="Village / Town address" />
                  </div>

                  <SectionTitle icon="🚜" text="Equipment Details" />
                  <MultiSelect label="Equipment Types (select all you own)" options={EQUIPMENT_TYPES} selected={equip.equipment_types} onChange={v => setEquip(q => ({ ...q, equipment_types: v }))} color="#f59e0b" />
                  <div style={row2}>
                    <div>
                      <label style={lbl}>Total Equipment Count</label>
                      <input style={inp} value={equip.equipment_count} onChange={ue('equipment_count')} placeholder="e.g. 2" type="number" min="1" />
                    </div>
                    <div>
                      <label style={lbl}>Service Radius (km)</label>
                      <input style={inp} value={equip.service_radius_km} onChange={ue('service_radius_km')} placeholder="e.g. 50" type="number" min="0" />
                    </div>
                  </div>
                  <div style={row2}>
                    <div>
                      <label style={lbl}>Rental Rate (₹ / day)</label>
                      <input style={inp} value={equip.rental_rate_per_day} onChange={ue('rental_rate_per_day')} placeholder="e.g. 1500" type="number" min="0" />
                    </div>
                    <div>
                      <label style={lbl}>Availability</label>
                      <select style={sel} value={equip.availability} onChange={ue('availability')}>
                        <option value="available">✅ Available Now</option>
                        <option value="partially">⚠️ Partially Available</option>
                        <option value="unavailable">❌ Not Available</option>
                      </select>
                    </div>
                  </div>
                  <div>
                    <label style={lbl}>GST Number (optional)</label>
                    <input style={inp} value={equip.gst_number} onChange={ue('gst_number')} placeholder="GST number if registered" />
                  </div>
                </>
              )}

              {/* ── STORAGE OWNER PROFILE ── */}
              {role === 'storage_owner' && (
                <>
                  <SectionTitle icon="📍" text="Storage Location" />
                  <div style={row2}>
                    <div>
                      <label style={lbl}>District *</label>
                      <select style={sel} value={storage.district} onChange={us('district')}>
                        <option value="">Select District</option>
                        {MH_DISTRICTS.map(d => <option key={d} value={d}>{d}</option>)}
                      </select>
                    </div>
                    <div>
                      <label style={lbl}>Taluka</label>
                      <input style={inp} value={storage.taluka} onChange={us('taluka')} placeholder="e.g. Lasalgaon" />
                    </div>
                  </div>
                  <div>
                    <label style={lbl}>Full Address</label>
                    <input style={inp} value={storage.address} onChange={us('address')} placeholder="Storage site address" />
                  </div>

                  <SectionTitle icon="❄️" text="Storage Details" />
                  <div style={row2}>
                    <div>
                      <label style={lbl}>Storage Type</label>
                      <select style={sel} value={storage.storage_type} onChange={us('storage_type')}>
                        <option value="">Select type</option>
                        {STORAGE_TYPES.map(t => <option key={t} value={t}>{t}</option>)}
                      </select>
                    </div>
                    <div>
                      <label style={lbl}>Total Capacity (tonnes)</label>
                      <input style={inp} value={storage.capacity_tonnes} onChange={us('capacity_tonnes')} placeholder="e.g. 500" type="number" min="0" />
                    </div>
                  </div>
                  <div style={row2}>
                    <div>
                      <label style={lbl}>Available Capacity (tonnes)</label>
                      <input style={inp} value={storage.available_tonnes} onChange={us('available_tonnes')} placeholder="e.g. 200" type="number" min="0" />
                    </div>
                    <div>
                      <label style={lbl}>Rate (₹ / tonne / month)</label>
                      <input style={inp} value={storage.rate_per_tonne} onChange={us('rate_per_tonne')} placeholder="e.g. 250" type="number" min="0" />
                    </div>
                  </div>
                  <MultiSelect label="Crops Stored" options={STORAGE_CROPS} selected={storage.crops_stored} onChange={v => setStorage(s => ({ ...s, crops_stored: v }))} color="#60a5fa" />
                  <MultiSelect label="Facilities Available" options={FACILITIES} selected={storage.facilities} onChange={v => setStorage(s => ({ ...s, facilities: v }))} color="#a78bfa" />
                  <div>
                    <label style={lbl}>Contact Person Name</label>
                    <input style={inp} value={storage.contact_person} onChange={us('contact_person')} placeholder="Manager / Owner name" />
                  </div>
                </>
              )}

              {error && <ErrorBox msg={error} />}

              <div style={{ display: 'flex', gap: '0.75rem', marginTop: '0.25rem' }}>
                <button onClick={() => { setStep(1); setError(''); }} style={{
                  flex: '0 0 auto', padding: '0.8rem 1.2rem', border: '1px solid rgba(255,255,255,0.12)',
                  background: 'transparent', color: '#9ca3af', borderRadius: '0.65rem', cursor: 'pointer',
                  fontWeight: 600, fontSize: '0.875rem', transition: 'all 0.2s',
                }}>← Back</button>
                <SubmitBtn loading={loading} label="✅ Create Account" onClick={handleRegister} />
              </div>
            </div>
          )}

        </div>

        <div style={{ textAlign: 'center', marginTop: '1.25rem' }}>
          <Link href="/" style={{ color: '#4b5563', fontSize: '0.78rem', textDecoration: 'none' }}>← Back to Home</Link>
        </div>
      </div>

      <style>{`
        @keyframes spin { to { transform: rotate(360deg); } }
        input:focus, select:focus { border-color: rgba(34,197,94,0.55) !important; }
        input::placeholder { color: #4b5563; }
        select option { background: #0d2211; color: white; }
        ::-webkit-scrollbar { width: 4px; } ::-webkit-scrollbar-track { background: transparent; }
        ::-webkit-scrollbar-thumb { background: rgba(34,197,94,0.3); border-radius: 9999px; }
      `}</style>
    </div>
  );
}

// ─── Small helper components ────────────────────────────────────────────────────

function SectionTitle({ icon, text }: { icon: string; text: string }) {
  return (
    <div style={{
      display: 'flex', alignItems: 'center', gap: '0.5rem',
      borderBottom: '1px solid rgba(34,197,94,0.15)', paddingBottom: '0.4rem', marginTop: '0.25rem',
    }}>
      <span>{icon}</span>
      <span style={{ fontSize: '0.8rem', fontWeight: 700, color: '#22c55e', letterSpacing: '0.05em', textTransform: 'uppercase' }}>{text}</span>
    </div>
  );
}

function ErrorBox({ msg }: { msg: string }) {
  return (
    <div style={{
      padding: '0.7rem 0.85rem', background: 'rgba(239,68,68,0.08)',
      border: '1px solid rgba(239,68,68,0.3)', borderRadius: '0.5rem',
      color: '#ef4444', fontSize: '0.82rem', lineHeight: 1.4,
    }}>⚠️ {msg}</div>
  );
}

function SubmitBtn({ loading, label, onClick }: { loading: boolean; label: string; onClick: () => void }) {
  return (
    <button
      disabled={loading}
      onClick={onClick}
      style={{
        flex: 1, padding: '0.85rem', border: 'none', borderRadius: '0.65rem',
        background: loading ? '#374151' : 'linear-gradient(135deg,#16a34a,#15803d)',
        color: 'white', fontWeight: 700, fontSize: '0.95rem',
        cursor: loading ? 'not-allowed' : 'pointer', transition: 'all 0.2s',
        boxShadow: loading ? 'none' : '0 4px 12px rgba(22,163,74,0.35)',
        display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '0.4rem',
      }}
    >
      {loading ? <><span style={{ display: 'inline-block', animation: 'spin 1s linear infinite' }}>⏳</span> Please wait…</> : label}
    </button>
  );
}
