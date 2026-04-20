'use client';
import { useState } from 'react';
import { useAuth } from '@/lib/AuthContext';
import type { FarmerProfile, EquipmentOwnerProfile, StorageOwnerProfile } from '@/services/auth';

const SOIL_TYPES    = ['Black (Regur)','Red','Sandy','Loamy','Laterite','Mixed'];
const IRRIG_TYPES   = ['Drip','Sprinkler','Canal / River','Open Well / Borewell','Rainfed (No irrigation)'];
const CROPS         = ['Cotton','Soybean','Sugarcane','Onion','Wheat','Jowar','Bajra','Tur (Pigeon Pea)','Gram (Chana)','Grapes','Pomegranate','Banana','Orange','Mango','Tomato','Potato','Rice','Maize','Turmeric','Ginger'];
const LANGUAGES     = [{ value:'mr', label:'मराठी (Marathi)' },{ value:'hi', label:'हिंदी (Hindi)' },{ value:'en', label:'English' }];
const EQUIP_TYPES   = ['Tractor','Power Tiller','Harvester / Combine','Thresher','Drone (Sprayer)','Rotavator','Plough','Seed Drill'];
const STORAGE_TYPES = ['Cold Storage','Warehouse','Grain Silo','Open Yard / Godown','Onion Chal'];
const FACILITIES    = ['Temperature Control','Humidity Control','24×7 Security','Fire Safety','Loading Dock','Fumigation'];

// ─── Styles ────────────────────────────────────────────────────────────────────
const cardSt: React.CSSProperties = {
  background: 'rgba(13,26,14,0.7)', border: '1px solid rgba(34,197,94,0.15)',
  borderRadius: '1rem', padding: '1.25rem', backdropFilter: 'blur(8px)',
};
const labelSt: React.CSSProperties = { fontSize: '0.72rem', color: '#6b7280', display: 'block', marginBottom: '0.25rem', fontWeight: 500 };
const valSt:   React.CSSProperties = { color: '#e2e8d0', fontWeight: 500, fontSize: '0.9rem' };
const emSt:    React.CSSProperties = { ...valSt, color: '#4b5563', fontStyle: 'italic' };

function InfoRow({ label, value, fullWidth }: { label: string; value?: string | boolean | null; fullWidth?: boolean }) {
  const display = value === true ? '✅ Yes' : value === false ? '❌ No' : (value || null);
  return (
    <div style={fullWidth ? { gridColumn: '1 / -1' } : {}}>
      <label style={labelSt}>{label}</label>
      <div style={display ? valSt : emSt}>{display || '—'}</div>
    </div>
  );
}

function SectionTitle({ icon, text, color = '#22c55e' }: { icon: string; text: string; color?: string }) {
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1rem', paddingBottom: '0.5rem', borderBottom: '1px solid rgba(34,197,94,0.12)' }}>
      <span style={{ fontSize: '1.1rem' }}>{icon}</span>
      <span style={{ fontSize: '0.72rem', fontWeight: 800, color, letterSpacing: '0.08em', textTransform: 'uppercase' }}>{text}</span>
    </div>
  );
}

function PillList({ items, color }: { items: string[]; color: string }) {
  if (!items?.length) return <div style={emSt}>—</div>;
  return (
    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.35rem', marginTop: '0.25rem' }}>
      {items.map(item => (
        <span key={item} style={{ background: `${color}18`, border: `1px solid ${color}40`, color, padding: '0.2rem 0.6rem', borderRadius: '9999px', fontSize: '0.75rem', fontWeight: 500 }}>
          {item}
        </span>
      ))}
    </div>
  );
}

const grid2: React.CSSProperties = { display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.85rem' };

// ─── Role-icon map ──────────────────────────────────────────────────────────────
const ROLE_ICONS: Record<string, string> = { farmer: '👨‍🌾', equipment_owner: '🚜', storage_owner: '❄️' };

export default function ProfilePage() {
  const { user } = useAuth();
  const [copied, setCopied]   = useState(false);

  if (!user) return (
    <div style={{ ...cardSt, padding: '3rem', textAlign: 'center' }}>
      <div style={{ fontSize: '3rem', marginBottom: '1rem' }}>🌾</div>
      <h2 style={{ color: '#f0fdf4', marginBottom: '0.5rem' }}>Please Login First</h2>
      <a href="/auth" style={{ display: 'inline-block', marginTop: '1rem', background: 'linear-gradient(135deg,#16a34a,#15803d)', color: 'white', padding: '0.7rem 1.5rem', borderRadius: '0.6rem', textDecoration: 'none', fontWeight: 700 }}>
        Login / Register
      </a>
    </div>
  );

  const profile = user.profile as any;
  const isFarmer  = user.role === 'farmer';
  const isEquip   = user.role === 'equipment_owner';
  const isStorage = user.role === 'storage_owner';

  const copyMobile = () => {
    navigator.clipboard.writeText(user.mobile || '');
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  return (
    <div style={{ maxWidth: '900px' }}>
      {/* ── Header ── */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
        <div>
          <h1 style={{ fontSize: '1.4rem', fontWeight: 800, color: '#f0fdf4' }}>
            {ROLE_ICONS[user.role] || '👤'} My Profile
          </h1>
          <p style={{ color: '#6b7280', fontSize: '0.82rem', marginTop: '0.2rem' }}>Your account & farm details — stored securely on this device</p>
        </div>
        <a href="/auth" onClick={e => { e.preventDefault(); localStorage.clear(); window.location.href = '/auth'; }}
          style={{ background: 'rgba(239,68,68,0.08)', border: '1px solid rgba(239,68,68,0.25)', color: '#ef4444', padding: '0.5rem 1rem', borderRadius: '0.5rem', fontSize: '0.8rem', fontWeight: 600, cursor: 'pointer', textDecoration: 'none' }}>
          🚪 Logout
        </a>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '190px 1fr', gap: '1.25rem' }} className="profile-grid">

        {/* ── Avatar card ── */}
        <div style={{ ...cardSt, textAlign: 'center', height: 'fit-content', padding: '1.75rem 1rem' }}>
          <div style={{ width: '72px', height: '72px', borderRadius: '50%', background: 'linear-gradient(135deg,#16a34a,#f59e0b)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '2rem', margin: '0 auto 1rem', boxShadow: '0 0 0 4px rgba(34,197,94,0.15)' }}>
            {ROLE_ICONS[user.role] || '👤'}
          </div>
          <div style={{ fontWeight: 800, color: '#f0fdf4', fontSize: '0.95rem', marginBottom: '0.35rem', lineHeight: 1.3 }}>{user.full_name}</div>
          <button onClick={copyMobile} title="Copy mobile" style={{ color: '#9ca3af', fontSize: '0.78rem', background: 'none', border: 'none', cursor: 'pointer', padding: 0, marginBottom: '0.65rem' }}>
            📱 {user.mobile} {copied ? '✅' : ''}
          </button>
          <div style={{ display: 'inline-block', background: 'rgba(34,197,94,0.1)', color: '#22c55e', padding: '0.25rem 0.65rem', borderRadius: '9999px', fontSize: '0.72rem', fontWeight: 700, textTransform: 'capitalize', letterSpacing: '0.04em' }}>
            {user.role?.replace(/_/g, ' ')}
          </div>

          {/* Language badge */}
          <div style={{ marginTop: '0.75rem', fontSize: '0.72rem', color: '#4b5563' }}>
            🗣️ {LANGUAGES.find(l => l.value === user.preferred_language)?.label || 'Marathi'}
          </div>

          {/* District quick-view */}
          {profile?.district && (
            <div style={{ marginTop: '0.5rem', background: 'rgba(34,197,94,0.06)', border: '1px solid rgba(34,197,94,0.12)', borderRadius: '0.5rem', padding: '0.4rem 0.6rem', fontSize: '0.75rem', color: '#22c55e' }}>
              📍 {profile.district}
              {profile.taluka ? `, ${profile.taluka}` : ''}
              {profile.village ? `, ${profile.village}` : ''}
            </div>
          )}

          {/* Member since */}
          <div style={{ marginTop: '0.75rem', fontSize: '0.68rem', color: '#374151' }}>
            Member since {new Date(2025, 3, 1).toLocaleDateString('en-IN', { month: 'short', year: 'numeric' })}
          </div>
        </div>

        {/* ── Detail cards ── */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>

          {/* ── NO PROFILE WARNING ── */}
          {!profile && (
            <div style={{ background: 'rgba(245,158,11,0.08)', border: '1px solid rgba(245,158,11,0.25)', borderRadius: '0.75rem', padding: '1rem', display: 'flex', gap: '0.75rem', alignItems: 'center' }}>
              <span style={{ fontSize: '1.5rem' }}>⚠️</span>
              <div>
                <div style={{ color: '#f59e0b', fontWeight: 700, fontSize: '0.85rem' }}>Profile Incomplete</div>
                <div style={{ color: '#9ca3af', fontSize: '0.78rem', marginTop: '0.15rem' }}>You haven't filled in your detailed profile yet.</div>
                <a href="/auth" style={{ display: 'inline-block', marginTop: '0.5rem', color: '#22c55e', fontSize: '0.78rem', textDecoration: 'underline' }}>
                  Re-register to fill profile details →
                </a>
              </div>
            </div>
          )}

          {/* ── FARMER ── */}
          {isFarmer && (
            <>
              {/* Farm Location */}
              <div style={cardSt}>
                <SectionTitle icon="📍" text="Farm Location" />
                <div style={grid2}>
                  <InfoRow label="District / जिल्हा"   value={profile?.district} />
                  <InfoRow label="Taluka / तालुका"     value={profile?.taluka} />
                  <InfoRow label="Village / गाव"       value={profile?.village} />
                  <InfoRow label="Farming Experience"  value={profile?.farming_experience ? `${profile.farming_experience} years` : null} />
                </div>
              </div>

              {/* Farm Details */}
              <div style={cardSt}>
                <SectionTitle icon="🌾" text="Farm Details" />
                <div style={grid2}>
                  <InfoRow label="Land Area"       value={profile?.land_area_acres ? `${profile.land_area_acres} ${profile.land_area_unit || 'acres'}` : null} />
                  <InfoRow label="Soil Type"       value={profile?.soil_type} />
                  <InfoRow label="Irrigation Type" value={profile?.irrigation_type} />
                  <InfoRow label="Owns Tractor"    value={profile?.owns_tractor} />
                </div>
                <div style={{ marginTop: '0.85rem' }}>
                  <label style={labelSt}>Primary Crops / मुख्य पिके</label>
                  <PillList items={profile?.primary_crops || []} color="#22c55e" />
                </div>
              </div>

              {/* Identity */}
              {(profile?.aadhar_number || profile?.bank_account) && (
                <div style={cardSt}>
                  <SectionTitle icon="🪪" text="Identity Details" color="#a78bfa" />
                  <div style={grid2}>
                    {profile?.aadhar_number && <InfoRow label="Aadhaar (last 4)" value={`XXXX XXXX XXXX ${profile.aadhar_number}`} />}
                    {profile?.bank_account  && <InfoRow label="Bank Account"     value={profile.bank_account} />}
                  </div>
                </div>
              )}
            </>
          )}

          {/* ── EQUIPMENT OWNER ── */}
          {isEquip && (
            <>
              <div style={cardSt}>
                <SectionTitle icon="📍" text="Location" />
                <div style={grid2}>
                  <InfoRow label="District"       value={profile?.district} />
                  <InfoRow label="Taluka"         value={profile?.taluka} />
                  <InfoRow label="Contact Address" value={profile?.contact_address} fullWidth />
                </div>
              </div>
              <div style={cardSt}>
                <SectionTitle icon="🚜" text="Equipment Details" color="#f59e0b" />
                <div style={grid2}>
                  <InfoRow label="Equipment Count"        value={profile?.equipment_count} />
                  <InfoRow label="Rental Rate"            value={profile?.rental_rate_per_day ? `₹${profile.rental_rate_per_day}/day` : null} />
                  <InfoRow label="Service Radius"         value={profile?.service_radius_km ? `${profile.service_radius_km} km` : null} />
                  <InfoRow label="Availability"           value={profile?.availability} />
                  {profile?.gst_number && <InfoRow label="GST Number" value={profile.gst_number} />}
                </div>
                <div style={{ marginTop: '0.85rem' }}>
                  <label style={labelSt}>Equipment Types</label>
                  <PillList items={profile?.equipment_types || []} color="#f59e0b" />
                </div>
              </div>
            </>
          )}

          {/* ── STORAGE OWNER ── */}
          {isStorage && (
            <>
              <div style={cardSt}>
                <SectionTitle icon="📍" text="Storage Location" />
                <div style={grid2}>
                  <InfoRow label="District" value={profile?.district} />
                  <InfoRow label="Taluka"   value={profile?.taluka} />
                  <InfoRow label="Address"  value={profile?.address} fullWidth />
                </div>
              </div>
              <div style={cardSt}>
                <SectionTitle icon="❄️" text="Storage Details" color="#60a5fa" />
                <div style={grid2}>
                  <InfoRow label="Storage Type"       value={profile?.storage_type} />
                  <InfoRow label="Total Capacity"     value={profile?.capacity_tonnes ? `${profile.capacity_tonnes} tonnes` : null} />
                  <InfoRow label="Available Capacity" value={profile?.available_tonnes ? `${profile.available_tonnes} tonnes` : null} />
                  <InfoRow label="Rate"               value={profile?.rate_per_tonne ? `₹${profile.rate_per_tonne}/tonne/month` : null} />
                  {profile?.contact_person && <InfoRow label="Contact Person" value={profile.contact_person} />}
                </div>
                <div style={{ marginTop: '0.85rem' }}>
                  <label style={labelSt}>Crops Stored</label>
                  <PillList items={profile?.crops_stored || []} color="#60a5fa" />
                </div>
                <div style={{ marginTop: '0.75rem' }}>
                  <label style={labelSt}>Facilities Available</label>
                  <PillList items={profile?.facilities || []} color="#a78bfa" />
                </div>
              </div>
            </>
          )}

          {/* ── Account info ── */}
          <div style={cardSt}>
            <SectionTitle icon="⚙️" text="Account Info" color="#6b7280" />
            <div style={grid2}>
              <InfoRow label="User ID (local)" value={typeof user.id === 'string' ? user.id.slice(0,8) + '…' : String(user.id)} />
              <InfoRow label="Auth Method"     value="Local (this device)" />
              <InfoRow label="Language"        value={LANGUAGES.find(l => l.value === user.preferred_language)?.label} />
              <InfoRow label="Role"            value={user.role?.replace(/_/g, ' ')} />
            </div>
            <div style={{ marginTop: '1rem', background: 'rgba(245,158,11,0.07)', border: '1px solid rgba(245,158,11,0.2)', borderRadius: '0.6rem', padding: '0.65rem 0.9rem', fontSize: '0.75rem', color: '#d97706', lineHeight: 1.5 }}>
              ℹ️ Your profile is stored locally on this device in localStorage. Clearing browser data will remove it.
            </div>
          </div>
        </div>
      </div>

      <style>{`
        @media (max-width: 640px) {
          .profile-grid { grid-template-columns: 1fr !important; }
        }
      `}</style>
    </div>
  );
}
