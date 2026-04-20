'use client';
import { useState } from 'react';

const API = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000';

interface TreatmentData {
  immediate: string[];
  spray_schedule: string;
  organic: string;
  chemical: string;
}

interface Detection {
  disease: string;
  confidence: number;
  severity: string;
  icon: string;
  cause: string;
  spread: string;
  symptoms_matched: string[];
  treatment: TreatmentData;
  prevention: string[];
  lab_action: string;
  favorable: boolean;
  weather_note?: string;
  affected_area_estimate?: string;
  stage?: string;
}

interface ResultData {
  crop: string;
  district?: string;
  conditions?: { temperature: number; humidity: number };
  analysis_time: string;
  detections: Detection[];
  total_found: number;
  disclaimer: string;
  image_filename?: string;
  model?: string;
}

const CROPS = ['Cotton','Grapes','Tomato','Onion','Wheat','Soybean','Sugarcane','Potato','Garlic','Banana'];
const DISTRICTS = ['Nashik','Pune','Nagpur','Aurangabad','Solapur','Amravati','Latur','Jalgaon','Kolhapur','Sangli','Akola','Yavatmal','Nanded'];
const SEASONS = ['Kharif','Rabi','Zaid'];
const COMMON_SYMPTOMS = [
  'yellow leaves','holes in leaves','white powder on leaves','brown spots',
  'leaf curl','wilting','stunted growth','rust colored powder',
  'boll damage','striped leaves','sticky honeydew','root rot',
];

function SeverityBadge({ severity }: { severity: string }) {
  if (severity === 'high') return (
    <span style={{ background: 'rgba(239,68,68,0.12)', color: '#f87171', border: '1px solid rgba(239,68,68,0.3)', padding: '0.2rem 0.7rem', borderRadius: '9999px', fontSize: '0.7rem', fontWeight: 700, letterSpacing: '0.06em', textTransform: 'uppercase' }}>
      🔴 Critical
    </span>
  );
  if (severity === 'medium') return (
    <span style={{ background: 'rgba(245,158,11,0.12)', color: '#fbbf24', border: '1px solid rgba(245,158,11,0.3)', padding: '0.2rem 0.7rem', borderRadius: '9999px', fontSize: '0.7rem', fontWeight: 700, letterSpacing: '0.06em', textTransform: 'uppercase' }}>
      🟡 Moderate
    </span>
  );
  return (
    <span style={{ background: 'rgba(34,197,94,0.12)', color: '#4ade80', border: '1px solid rgba(34,197,94,0.3)', padding: '0.2rem 0.7rem', borderRadius: '9999px', fontSize: '0.7rem', fontWeight: 700, letterSpacing: '0.06em', textTransform: 'uppercase' }}>
      🟢 Minor
    </span>
  );
}

function ConfidenceBar({ value }: { value: number }) {
  const pct = Math.round(value * 100);
  const color = pct >= 80 ? 'linear-gradient(90deg,#16a34a,#22c55e)' : pct >= 60 ? 'linear-gradient(90deg,#d97706,#f59e0b)' : 'linear-gradient(90deg,#dc2626,#ef4444)';
  const textColor = pct >= 80 ? '#22c55e' : pct >= 60 ? '#f59e0b' : '#ef4444';
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
      <div style={{ flex: 1, height: '5px', background: 'rgba(255,255,255,0.06)', borderRadius: '9999px', overflow: 'hidden' }}>
        <div style={{ height: '100%', width: `${pct}%`, background: color, borderRadius: '9999px', transition: 'width 1.2s cubic-bezier(0.4,0,0.2,1)' }} />
      </div>
      <span style={{ fontSize: '0.75rem', fontWeight: 800, color: textColor, minWidth: '2.5rem', textAlign: 'right' }}>{pct}%</span>
    </div>
  );
}

function DetectionCard({ d, index }: { d: Detection; index: number }) {
  const [expanded, setExpanded] = useState(index === 0);
  const isPrimary = index === 0;

  return (
    <div style={{
      background: isPrimary
        ? 'linear-gradient(135deg, rgba(239,68,68,0.05) 0%, rgba(13,26,14,0.9) 100%)'
        : 'linear-gradient(135deg, rgba(13,26,14,0.85) 0%, rgba(9,18,10,0.9) 100%)',
      border: isPrimary ? '1px solid rgba(239,68,68,0.25)' : '1px solid rgba(34,197,94,0.12)',
      borderRadius: '1rem',
      overflow: 'hidden',
      marginBottom: '0.85rem',
      boxShadow: isPrimary ? '0 4px 30px rgba(239,68,68,0.08)' : '0 2px 16px rgba(0,0,0,0.2)',
      backdropFilter: 'blur(12px)',
      transition: 'box-shadow 0.3s ease',
    }}>
      {/* Top shimmer line */}
      <div style={{ height: '1px', background: isPrimary ? 'linear-gradient(90deg, transparent, rgba(239,68,68,0.4), transparent)' : 'linear-gradient(90deg, transparent, rgba(34,197,94,0.2), transparent)' }} />

      {/* Card Header */}
      <div
        onClick={() => setExpanded(e => !e)}
        style={{ padding: '1.1rem 1.25rem', display: 'flex', alignItems: 'center', gap: '1rem', cursor: 'pointer', transition: 'background 0.2s' }}
        onMouseEnter={e => (e.currentTarget.style.background = 'rgba(255,255,255,0.02)')}
        onMouseLeave={e => (e.currentTarget.style.background = 'transparent')}
      >
        <div style={{ fontSize: '2.5rem', flexShrink: 0, transition: 'transform 0.3s', transform: expanded ? 'scale(1.1)' : 'scale(1)' }}>{d.icon}</div>

        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', flexWrap: 'wrap', marginBottom: '0.4rem' }}>
            <span style={{ color: '#f0fdf4', fontWeight: 800, fontSize: '1rem', letterSpacing: '-0.01em' }}>{d.disease}</span>
            {isPrimary && <span style={{ background: 'rgba(239,68,68,0.15)', color: '#f87171', border: '1px solid rgba(239,68,68,0.3)', padding: '0.1rem 0.55rem', borderRadius: '9999px', fontSize: '0.6rem', fontWeight: 800, letterSpacing: '0.08em', textTransform: 'uppercase' }}>Primary</span>}
            {d.stage && <span style={{ background: 'rgba(34,197,94,0.1)', color: '#4ade80', border: '1px solid rgba(34,197,94,0.25)', padding: '0.1rem 0.55rem', borderRadius: '9999px', fontSize: '0.6rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.06em' }}>{d.stage} Stage</span>}
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', flexWrap: 'wrap' }}>
            <SeverityBadge severity={d.severity} />
            {d.affected_area_estimate && (
              <span style={{ fontSize: '0.72rem', color: '#9ca3af' }}>🛡️ Area: <strong style={{ color: '#d1d5db' }}>{d.affected_area_estimate}</strong></span>
            )}
          </div>
        </div>

        <div style={{ flexShrink: 0, textAlign: 'right', minWidth: '8rem' }}>
          <div style={{ fontSize: '0.6rem', color: '#6b7280', textTransform: 'uppercase', letterSpacing: '0.08em', fontWeight: 700, marginBottom: '0.35rem' }}>AI Confidence</div>
          <ConfidenceBar value={d.confidence} />
          <div style={{ marginTop: '0.6rem', fontSize: '0.6rem', color: '#4b5563', textTransform: 'uppercase', letterSpacing: '0.07em', fontWeight: 700, display: 'flex', alignItems: 'center', justifyContent: 'flex-end', gap: '0.3rem' }}>
            {expanded ? 'Collapse' : 'Expand'}
            <svg style={{ width: '10px', height: '10px', transition: 'transform 0.3s', transform: expanded ? 'rotate(180deg)' : 'rotate(0deg)' }} fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M19 9l-7 7-7-7" /></svg>
          </div>
        </div>
      </div>

      {/* Expandable Body */}
      <div style={{ maxHeight: expanded ? '2000px' : '0', overflow: 'hidden', transition: 'max-height 0.5s cubic-bezier(0.4,0,0.2,1)', opacity: expanded ? 1 : 0 }}>
        <div style={{ borderTop: '1px solid rgba(255,255,255,0.04)', padding: '1.25rem', display: 'flex', flexDirection: 'column', gap: '1.1rem' }}>

          {/* Weather Note */}
          {d.weather_note && (
            <div style={{
              padding: '0.8rem 1rem', borderRadius: '0.75rem', fontSize: '0.85rem', fontWeight: 500,
              display: 'flex', alignItems: 'flex-start', gap: '0.75rem',
              background: d.favorable ? 'rgba(239,68,68,0.07)' : 'rgba(34,197,94,0.07)',
              border: d.favorable ? '1px solid rgba(239,68,68,0.2)' : '1px solid rgba(34,197,94,0.2)',
              color: d.favorable ? '#fca5a5' : '#86efac',
            }}>
              <span style={{ fontSize: '1.1rem', flexShrink: 0 }}>{d.favorable ? '⚠️' : '🌤️'}</span>
              <span style={{ lineHeight: 1.6 }}>{d.weather_note}</span>
            </div>
          )}

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '1rem' }}>
            {/* Diagnostics Column */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
              <InfoBlock icon="🦠" label="Biological Cause" color="#22c55e" content={d.cause} />
              <InfoBlock icon="📡" label="Transmission Vector" color="#60a5fa" content={d.spread} />
              {d.symptoms_matched.length > 0 && (
                <div style={{ background: 'rgba(255,255,255,0.02)', border: '1px solid rgba(255,255,255,0.05)', borderRadius: '0.75rem', padding: '0.9rem' }}>
                  <div style={{ fontSize: '0.65rem', color: '#6b7280', fontWeight: 800, textTransform: 'uppercase', letterSpacing: '0.08em', marginBottom: '0.6rem' }}>Identified Symptoms</div>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.4rem' }}>
                    {d.symptoms_matched.map((s, i) => (
                      <span key={i} style={{ background: 'rgba(239,68,68,0.1)', border: '1px solid rgba(239,68,68,0.2)', color: '#fca5a5', padding: '0.2rem 0.6rem', borderRadius: '0.4rem', fontSize: '0.72rem', fontWeight: 600 }}>{s}</span>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* Treatment Column */}
            <div style={{ background: 'rgba(0,0,0,0.2)', border: '1px solid rgba(255,255,255,0.05)', borderRadius: '0.85rem', padding: '1rem', display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
              <div style={{ fontSize: '0.65rem', color: '#6b7280', fontWeight: 800, textTransform: 'uppercase', letterSpacing: '0.09em', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <span style={{ flex: 1, height: '1px', background: 'rgba(255,255,255,0.06)', display: 'block' }} />
                Treatment Protocol
                <span style={{ flex: 1, height: '1px', background: 'rgba(255,255,255,0.06)', display: 'block' }} />
              </div>

              {d.treatment.immediate?.length > 0 && (
                <TreatmentBlock
                  label="Immediate Action" icon="🚨"
                  accentColor="rgba(239,68,68,0.15)" borderColor="rgba(239,68,68,0.2)" textColor="#fca5a5"
                  content={d.treatment.immediate.map((t, i) => `${i + 1}. ${t}`).join('\n')}
                />
              )}
              {d.treatment.chemical && <TreatmentBlock label="Chemical Control" icon="🧪" accentColor="rgba(59,130,246,0.1)" borderColor="rgba(59,130,246,0.2)" textColor="#93c5fd" content={d.treatment.chemical} />}
              {d.treatment.organic && <TreatmentBlock label="Organic Option" icon="🌿" accentColor="rgba(34,197,94,0.1)" borderColor="rgba(34,197,94,0.2)" textColor="#86efac" content={d.treatment.organic} />}
              {d.treatment.spray_schedule && <TreatmentBlock label="Spray Schedule" icon="📅" accentColor="rgba(255,255,255,0.03)" borderColor="rgba(255,255,255,0.07)" textColor="#d1d5db" content={d.treatment.spray_schedule} />}
            </div>
          </div>

          {/* Divider */}
          <div style={{ height: '1px', background: 'linear-gradient(90deg, transparent, rgba(255,255,255,0.06), transparent)' }} />

          {/* Prevention + Lab Action */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '0.9rem' }}>
            <div>
              <div style={{ fontSize: '0.65rem', color: '#6b7280', fontWeight: 800, textTransform: 'uppercase', letterSpacing: '0.08em', marginBottom: '0.6rem' }}>🛡️ Prevention Measures</div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
                {d.prevention.map((p, i) => (
                  <div key={i} style={{ display: 'flex', gap: '0.6rem', alignItems: 'flex-start', padding: '0.5rem 0.75rem', background: 'rgba(255,255,255,0.02)', border: '1px solid rgba(255,255,255,0.04)', borderRadius: '0.5rem'  }}>
                    <span style={{ color: '#22c55e', fontSize: '0.7rem', marginTop: '0.1rem', flexShrink: 0 }}>✔</span>
                    <span style={{ fontSize: '0.82rem', color: '#d1d5db', lineHeight: 1.55 }}>{p}</span>
                  </div>
                ))}
              </div>
            </div>

            <div style={{ background: 'linear-gradient(135deg, rgba(139,92,246,0.08), rgba(109,40,217,0.04))', border: '1px solid rgba(139,92,246,0.2)', borderRadius: '0.85rem', padding: '1rem', display: 'flex', gap: '0.9rem', alignItems: 'flex-start' }}>
              <span style={{ fontSize: '1.6rem', marginTop: '0.2rem', filter: 'drop-shadow(0 0 8px rgba(139,92,246,0.5))' }}>🔬</span>
              <div>
                <div style={{ fontSize: '0.62rem', color: '#a78bfa', fontWeight: 800, textTransform: 'uppercase', letterSpacing: '0.08em', marginBottom: '0.4rem' }}>Expert Consultation</div>
                <p style={{ fontSize: '0.84rem', color: '#e2e8d0', lineHeight: 1.65 }}>{d.lab_action}</p>
              </div>
            </div>
          </div>

        </div>
      </div>
    </div>
  );
}

function InfoBlock({ icon, label, color, content }: { icon: string; label: string; color: string; content: string }) {
  return (
    <div style={{ background: 'rgba(255,255,255,0.02)', border: '1px solid rgba(255,255,255,0.05)', borderRadius: '0.75rem', padding: '0.85rem' }}>
      <div style={{ fontSize: '0.65rem', color, fontWeight: 800, textTransform: 'uppercase', letterSpacing: '0.08em', marginBottom: '0.45rem', display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
        <span>{icon}</span> {label}
      </div>
      <p style={{ fontSize: '0.84rem', color: '#d1d5db', lineHeight: 1.65 }}>{content}</p>
    </div>
  );
}

function TreatmentBlock({ label, icon, accentColor, borderColor, textColor, content }: {
  label: string; icon: string; accentColor: string; borderColor: string; textColor: string; content: string;
}) {
  return (
    <div style={{ background: accentColor, border: `1px solid ${borderColor}`, borderRadius: '0.65rem', padding: '0.75rem' }}>
      <div style={{ fontSize: '0.62rem', color: textColor, fontWeight: 800, textTransform: 'uppercase', letterSpacing: '0.08em', marginBottom: '0.4rem', display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
        <span>{icon}</span> {label}
      </div>
      <p style={{ fontSize: '0.82rem', color: '#d1d5db', lineHeight: 1.6, whiteSpace: 'pre-line' }}>{content}</p>
    </div>
  );
}

export default function DiseasePage() {
  const [mode, setMode] = useState<'symptom' | 'image'>('symptom');
  const [crop, setCrop] = useState('Cotton');
  const [symptoms, setSymptoms] = useState('');
  const [district, setDistrict] = useState('Nashik');
  const [season, setSeason] = useState('Kharif');
  const [temperature, setTemperature] = useState(28);
  const [humidity, setHumidity] = useState(65);
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [imagePreview, setImagePreview] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<ResultData | null>(null);
  const [error, setError] = useState('');

  const toggleSymptom = (s: string) => {
    setSymptoms(prev => {
      const parts = prev.split(',').map(x => x.trim()).filter(Boolean);
      if (parts.includes(s)) return parts.filter(x => x !== s).join(', ');
      return [...parts, s].join(', ');
    });
  };

  const handleImageChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (!f) return;
    setImageFile(f);
    const reader = new FileReader();
    reader.onload = ev => setImagePreview(ev.target?.result as string);
    reader.readAsDataURL(f);
  };

  const analyze = async () => {
    setLoading(true); setError(''); setResult(null);
    try {
      let data: ResultData;
      if (mode === 'image' && imageFile) {
        const fd = new FormData();
        fd.append('image', imageFile); fd.append('crop', crop);
        fd.append('district', district); fd.append('temperature', temperature.toString()); fd.append('humidity', humidity.toString());
        const r = await fetch(`${API}/disease/detect-image`, { method: 'POST', body: fd });
        if (!r.ok) throw new Error(await r.text());
        data = await r.json();
      } else {
        const r = await fetch(`${API}/disease/detect`, {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ crop, symptoms, district, season, temperature, humidity }),
        });
        if (!r.ok) throw new Error(await r.text());
        data = await r.json();
      }
      setResult(data);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Analysis failed. Please check backend connection.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ minHeight: '100vh', paddingBottom: '4rem' }}>
      <style>{`
        @keyframes scan-line {
          0% { top: 0%; opacity: 0; }
          5% { opacity: 1; }
          95% { opacity: 1; }
          100% { top: 100%; opacity: 0; }
        }
        @keyframes pulse-ring {
          0%, 100% { box-shadow: 0 0 0 0 rgba(34,197,94,0.25); }
          50% { box-shadow: 0 0 0 10px rgba(34,197,94,0); }
        }
        @keyframes fade-up {
          from { opacity: 0; transform: translateY(14px); }
          to { opacity: 1; transform: translateY(0); }
        }
        .disease-card-enter { animation: fade-up 0.45s ease forwards; }
        .symptom-tag:hover { transform: translateY(-1px); }
        .analyze-btn:hover:not(:disabled) { transform: translateY(-1px); box-shadow: 0 12px 40px rgba(22,163,74,0.5) !important; }
        .analyze-btn:active:not(:disabled) { transform: translateY(0); }
        .select-field:focus { border-color: rgba(34,197,94,0.5) !important; box-shadow: 0 0 0 3px rgba(34,197,94,0.08) !important; }
      `}</style>

      {/* ─── Page Header ─── */}
      <div style={{
        background: 'linear-gradient(180deg, rgba(13,26,14,0.6) 0%, transparent 100%)',
        borderBottom: '1px solid rgba(34,197,94,0.1)',
        padding: '1.5rem 0 1.25rem',
        marginBottom: '1.75rem',
      }}>
        <div style={{ maxWidth: '1200px', margin: '0 auto', padding: '0 1.5rem', display: 'flex', alignItems: 'center', gap: '1.1rem' }}>
          <div style={{
            width: '52px', height: '52px', borderRadius: '14px', flexShrink: 0,
            background: 'linear-gradient(135deg, #22c55e 0%, #065f46 100%)',
            display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '1.6rem',
            boxShadow: '0 0 24px rgba(34,197,94,0.3)', animation: 'pulse-ring 2.5s infinite',
          }}>🔬</div>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '0.2rem' }}>
              <h1 style={{ fontSize: '1.5rem', fontWeight: 900, color: '#f0fdf4', letterSpacing: '-0.02em', margin: 0 }}>
                AI Pathology Lab
              </h1>
              <span style={{ background: 'rgba(34,197,94,0.12)', color: '#4ade80', border: '1px solid rgba(34,197,94,0.25)', padding: '0.15rem 0.6rem', borderRadius: '9999px', fontSize: '0.6rem', fontWeight: 800, letterSpacing: '0.08em', textTransform: 'uppercase' }}>
                v2.0 Beta
              </span>
            </div>
            <p style={{ color: '#6b7280', fontSize: '0.85rem', margin: 0, fontWeight: 400 }}>
              Instant symptom &amp; image-based crop disease diagnosis — 2,400+ signatures
            </p>
          </div>

          {/* Live Indicator */}
          <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: '0.5rem', background: 'rgba(34,197,94,0.06)', border: '1px solid rgba(34,197,94,0.18)', borderRadius: '9999px', padding: '0.35rem 0.9rem' }}>
            <span style={{ width: '7px', height: '7px', borderRadius: '50%', background: '#22c55e', boxShadow: '0 0 6px #22c55e', animation: 'pulse-ring 1.5s infinite', flexShrink: 0 }} />
            <span style={{ fontSize: '0.72rem', color: '#22c55e', fontWeight: 700, letterSpacing: '0.05em' }}>LIVE</span>
          </div>
        </div>
      </div>

      {/* ─── Main Content ─── */}
      <div style={{ maxWidth: '1200px', margin: '0 auto', padding: '0 1.5rem', display: 'grid', gridTemplateColumns: '380px 1fr', gap: '1.5rem', alignItems: 'start' }}>

        {/* ══════ LEFT PANEL ══════ */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem', position: 'sticky', top: '72px' }}>

          {/* Mode Toggle */}
          <div style={{ background: 'rgba(0,0,0,0.35)', border: '1px solid rgba(34,197,94,0.1)', borderRadius: '0.9rem', padding: '0.3rem', display: 'flex', gap: '0.3rem' }}>
            {(['symptom', 'image'] as const).map(m => (
              <button key={m} onClick={() => setMode(m)} style={{
                flex: 1, padding: '0.6rem 0', borderRadius: '0.65rem', fontSize: '0.82rem', fontWeight: 700,
                cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '0.4rem',
                transition: 'all 0.25s ease', border: 'none',
                background: mode === m ? 'linear-gradient(135deg, #16a34a, #15803d)' : 'transparent',
                color: mode === m ? '#fff' : '#6b7280',
                boxShadow: mode === m ? '0 4px 14px rgba(22,163,74,0.3)' : 'none',
              }}>
                <span>{m === 'symptom' ? '📝' : '📷'}</span>
                {m === 'symptom' ? 'Symptoms' : 'Photo Scan'}
              </button>
            ))}
          </div>

          {/* Crop Context Card */}
          <div style={{ background: 'linear-gradient(135deg, rgba(13,26,14,0.85), rgba(9,18,10,0.9))', border: '1px solid rgba(34,197,94,0.12)', borderRadius: '1rem', padding: '1.1rem', display: 'flex', flexDirection: 'column', gap: '0.9rem', backdropFilter: 'blur(12px)' }}>
            <SectionTitle icon="🌾" label="Crop Context" color="#22c55e" />

            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.1rem' }}>
              <FieldLabel>Target Crop</FieldLabel>
              <select className="select-field" value={crop} onChange={e => setCrop(e.target.value)} style={selectStyle}>
                {CROPS.map(c => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.7rem' }}>
              <div>
                <FieldLabel>District</FieldLabel>
                <select className="select-field" value={district} onChange={e => setDistrict(e.target.value)} style={selectStyle}>
                  {DISTRICTS.map(d => <option key={d} value={d}>{d}</option>)}
                </select>
              </div>
              <div>
                <FieldLabel>Season</FieldLabel>
                <select className="select-field" value={season} onChange={e => setSeason(e.target.value)} style={selectStyle}>
                  {SEASONS.map(s => <option key={s} value={s}>{s}</option>)}
                </select>
              </div>
            </div>

            {/* Environment sliders */}
            <div style={{ background: 'rgba(0,0,0,0.2)', border: '1px solid rgba(255,255,255,0.04)', borderRadius: '0.75rem', padding: '0.85rem', display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
              <SliderField label="Temperature" value={temperature} unit="°C" min={15} max={45} color="#22c55e"
                onChange={v => setTemperature(v)} />
              <SliderField label="Humidity" value={humidity} unit="%" min={20} max={100} color="#60a5fa"
                onChange={v => setHumidity(v)} />
            </div>
          </div>

          {/* Input Method Card */}
          <div style={{ background: 'linear-gradient(135deg, rgba(13,26,14,0.85), rgba(9,18,10,0.9))', border: mode === 'image' && imageFile ? '1px solid rgba(34,197,94,0.3)' : '1px solid rgba(34,197,94,0.12)', borderRadius: '1rem', padding: '1.1rem', display: 'flex', flexDirection: 'column', gap: '0.9rem', backdropFilter: 'blur(12px)', transition: 'border-color 0.3s' }}>

            {mode === 'symptom' ? (
              <>
                <SectionTitle icon="🔍" label="Observations" color="#60a5fa" />
                <textarea
                  value={symptoms}
                  onChange={e => setSymptoms(e.target.value)}
                  rows={3}
                  placeholder="Describe what you see on the plant… e.g. yellow spots on leaves, wilting, brown edges"
                  style={{ ...selectStyle, resize: 'none', lineHeight: 1.6 }}
                />
                <div style={{ background: 'rgba(0,0,0,0.15)', borderRadius: '0.7rem', padding: '0.75rem' }}>
                  <div style={{ fontSize: '0.62rem', color: '#4b5563', fontWeight: 800, textTransform: 'uppercase', letterSpacing: '0.08em', marginBottom: '0.6rem' }}>Quick Tags</div>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.4rem' }}>
                    {COMMON_SYMPTOMS.map(s => {
                      const active = symptoms.includes(s);
                      return (
                        <button key={s} onClick={() => toggleSymptom(s)} className="symptom-tag" style={{
                          padding: '0.3rem 0.65rem', borderRadius: '0.45rem', fontSize: '0.72rem', fontWeight: 600,
                          cursor: 'pointer', transition: 'all 0.2s ease', border: '1px solid',
                          background: active ? 'rgba(34,197,94,0.12)' : 'rgba(255,255,255,0.03)',
                          color: active ? '#4ade80' : '#6b7280',
                          borderColor: active ? 'rgba(34,197,94,0.35)' : 'rgba(255,255,255,0.07)',
                        }}>
                          {active ? '✓ ' : ''}{s}
                        </button>
                      );
                    })}
                  </div>
                </div>
              </>
            ) : (
              <>
                <SectionTitle icon="📷" label="Camera Input" color="#60a5fa" />
                <label style={{ cursor: 'pointer', display: 'block' }}>
                  <div style={{
                    border: `2px dashed ${imagePreview ? 'rgba(34,197,94,0.4)' : 'rgba(255,255,255,0.1)'}`,
                    borderRadius: '0.85rem', padding: '2rem 1rem', textAlign: 'center',
                    transition: 'all 0.3s ease', position: 'relative', overflow: 'hidden',
                    background: imagePreview ? 'rgba(34,197,94,0.04)' : 'rgba(0,0,0,0.15)',
                  }}
                    onMouseEnter={e => { if (!imagePreview) e.currentTarget.style.borderColor = 'rgba(34,197,94,0.3)'; }}
                    onMouseLeave={e => { if (!imagePreview) e.currentTarget.style.borderColor = 'rgba(255,255,255,0.1)'; }}
                  >
                    {imagePreview && (
                      <div style={{ position: 'absolute', inset: 0, opacity: 0.15, filter: 'blur(16px)' }}>
                        <img src={imagePreview} alt="" style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
                      </div>
                    )}
                    <div style={{ position: 'relative', zIndex: 10, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '0.6rem' }}>
                      {imagePreview ? (
                        <img src={imagePreview} alt="Target" style={{ height: '130px', objectFit: 'contain', borderRadius: '0.65rem', border: '1px solid rgba(255,255,255,0.1)', boxShadow: '0 4px 20px rgba(0,0,0,0.4)' }} />
                      ) : (
                        <>
                          <div style={{ width: '52px', height: '52px', borderRadius: '50%', background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.08)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                            <svg style={{ width: '26px', height: '26px', color: '#6b7280' }} fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M3 9a2 2 0 012-2h.93a2 2 0 001.664-.89l.812-1.22A2 2 0 0110.07 4h3.86a2 2 0 011.664.89l.812 1.22A2 2 0 0018.07 7H19a2 2 0 012 2v9a2 2 0 01-2 2H5a2 2 0 01-2-2V9z" /><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M15 13a3 3 0 11-6 0 3 3 0 016 0z" /></svg>
                          </div>
                          <p style={{ color: '#d1d5db', fontWeight: 600, fontSize: '0.85rem', margin: 0 }}>Upload crop photo</p>
                          <p style={{ color: '#4b5563', fontSize: '0.72rem', margin: 0 }}>JPG / PNG · max 10 MB</p>
                        </>
                      )}
                    </div>
                  </div>
                  <input type="file" accept="image/*" onChange={handleImageChange} style={{ display: 'none' }} />
                </label>

                {imageFile && (
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', background: 'rgba(34,197,94,0.06)', border: '1px solid rgba(34,197,94,0.2)', borderRadius: '0.6rem', padding: '0.55rem 0.8rem' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', overflow: 'hidden' }}>
                      <span style={{ background: 'rgba(34,197,94,0.2)', color: '#4ade80', width: '22px', height: '22px', borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '0.65rem', flexShrink: 0 }}>✓</span>
                      <span style={{ fontSize: '0.78rem', color: '#d1d5db', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{imageFile.name}</span>
                      <span style={{ fontSize: '0.68rem', color: '#6b7280', flexShrink: 0 }}>({(imageFile.size / 1024 / 1024).toFixed(1)} MB)</span>
                    </div>
                    <button onClick={e => { e.preventDefault(); setImageFile(null); setImagePreview(null); }}
                      style={{ color: '#ef4444', background: 'none', border: 'none', cursor: 'pointer', padding: '0.25rem', borderRadius: '0.4rem', flexShrink: 0 }}>
                      <svg style={{ width: '14px', height: '14px' }} fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" /></svg>
                    </button>
                  </div>
                )}
              </>
            )}
          </div>

          {/* Analyze Button */}
          <button
            className="analyze-btn"
            onClick={analyze}
            disabled={loading || (mode === 'image' && !imageFile)}
            style={{
              width: '100%', padding: '0.9rem', borderRadius: '0.85rem', fontSize: '0.95rem', fontWeight: 800,
              cursor: loading || (mode === 'image' && !imageFile) ? 'not-allowed' : 'pointer',
              border: 'none', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '0.6rem',
              transition: 'all 0.25s ease',
              background: loading || (mode === 'image' && !imageFile)
                ? 'rgba(255,255,255,0.05)' : 'linear-gradient(135deg, #16a34a, #15803d)',
              color: loading || (mode === 'image' && !imageFile) ? '#4b5563' : '#fff',
              boxShadow: loading || (mode === 'image' && !imageFile) ? 'none' : '0 8px 28px rgba(22,163,74,0.35)',
            }}
          >
            {loading ? (
              <>
                <div style={{ width: '18px', height: '18px', border: '2px solid rgba(255,255,255,0.2)', borderTopColor: '#fff', borderRadius: '50%', animation: 'spin 0.75s linear infinite', flexShrink: 0 }} />
                <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>
                Scanning Neural Net…
              </>
            ) : (
              <>
                <svg style={{ width: '18px', height: '18px' }} fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M13 10V3L4 14h7v7l9-11h-7z" /></svg>
                {mode === 'image' ? 'Run Image Diagnosis' : 'Analyze Symptoms'}
              </>
            )}
          </button>

          {error && (
            <div style={{ background: 'rgba(239,68,68,0.08)', border: '1px solid rgba(239,68,68,0.25)', borderRadius: '0.75rem', padding: '0.85rem 1rem', display: 'flex', alignItems: 'flex-start', gap: '0.65rem' }}>
              <span style={{ fontSize: '1rem', flexShrink: 0 }}>⚠️</span>
              <p style={{ fontSize: '0.83rem', color: '#fca5a5', lineHeight: 1.6, margin: 0 }}>{error}</p>
            </div>
          )}
        </div>

        {/* ══════ RIGHT PANEL ══════ */}
        <div style={{ minWidth: 0 }}>

          {/* Empty State */}
          {!result && !loading && (
            <div style={{
              minHeight: '520px', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center',
              textAlign: 'center', padding: '3rem 2rem',
              background: 'linear-gradient(135deg, rgba(13,26,14,0.4), rgba(9,18,10,0.6))',
              border: '1px dashed rgba(34,197,94,0.15)', borderRadius: '1.25rem',
            }}>
              <div style={{
                width: '88px', height: '88px', borderRadius: '50%', marginBottom: '1.5rem',
                background: 'rgba(34,197,94,0.06)', border: '1px solid rgba(34,197,94,0.12)',
                display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '2.8rem',
              }}>🧬</div>
              <h3 style={{ fontSize: '1.3rem', fontWeight: 900, color: '#e2e8d0', letterSpacing: '-0.01em', marginBottom: '0.75rem' }}>
                Awaiting Scan Input
              </h3>
              <p style={{ fontSize: '0.88rem', color: '#4b5563', maxWidth: '340px', lineHeight: 1.75, fontWeight: 400, margin: 0 }}>
                Configure your crop environment and describe symptoms or upload an image. Our AI analyzes <strong style={{ color: '#6b7280' }}>2,400+ disease signatures</strong> instantly.
              </p>

              {/* Decorative steps */}
              <div style={{ marginTop: '2.5rem', display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
                {['Set crop context', 'Add symptoms / photo', 'Run analysis'].map((step, i) => (
                  <div key={i} style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', background: 'rgba(34,197,94,0.06)', border: '1px solid rgba(34,197,94,0.12)', borderRadius: '9999px', padding: '0.3rem 0.75rem' }}>
                      <span style={{ width: '18px', height: '18px', borderRadius: '50%', background: 'rgba(34,197,94,0.15)', color: '#22c55e', fontSize: '0.62rem', fontWeight: 800, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>{i + 1}</span>
                      <span style={{ fontSize: '0.72rem', color: '#6b7280', fontWeight: 600, whiteSpace: 'nowrap' }}>{step}</span>
                    </div>
                    {i < 2 && <span style={{ color: 'rgba(34,197,94,0.2)', fontSize: '0.8rem' }}>→</span>}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Loading State */}
          {loading && (
            <div style={{
              minHeight: '520px', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center',
              background: 'linear-gradient(135deg, rgba(13,26,14,0.5), rgba(9,18,10,0.7))',
              border: '1px solid rgba(34,197,94,0.1)', borderRadius: '1.25rem', overflow: 'hidden', position: 'relative',
            }}>
              {/* Scan line */}
              <div style={{ position: 'absolute', left: 0, right: 0, height: '2px', background: 'linear-gradient(90deg, transparent 0%, #22c55e 30%, #4ade80 50%, #22c55e 70%, transparent 100%)', boxShadow: '0 0 16px rgba(34,197,94,0.8)', animation: 'scan-line 2.2s ease-in-out infinite' }} />

              <div style={{ position: 'relative', marginBottom: '2rem' }}>
                <div style={{ width: '72px', height: '72px', borderRadius: '50%', border: '2px solid rgba(34,197,94,0.1)', borderTopColor: '#22c55e', animation: 'spin 0.8s linear infinite' }} />
                <div style={{ position: 'absolute', inset: '0', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '1.75rem' }}>🦠</div>
              </div>
              <h3 style={{ color: '#22c55e', fontWeight: 800, fontSize: '1.1rem', marginBottom: '0.5rem', letterSpacing: '0.02em' }}>
                Processing Telemetry…
              </h3>
              <p style={{ color: '#4b5563', fontSize: '0.85rem', marginBottom: '0.3rem' }}>Identifying biological signatures</p>
              <p style={{ color: '#374151', fontSize: '0.78rem' }}>Generating localized treatment protocol</p>
            </div>
          )}

          {/* Results */}
          {result && !loading && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem', animation: 'fade-up 0.4s ease forwards' }}>

              {/* Result Meta Header */}
              <div style={{
                background: 'linear-gradient(135deg, rgba(13,26,14,0.85), rgba(9,18,10,0.9))',
                border: '1px solid rgba(34,197,94,0.15)', borderRadius: '1rem', padding: '1.1rem 1.25rem',
                display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '1rem',
                backdropFilter: 'blur(12px)',
              }}>
                <div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.4rem' }}>
                    <span style={{ fontSize: '0.6rem', color: '#6b7280', fontWeight: 800, textTransform: 'uppercase', letterSpacing: '0.08em' }}>Diagnostic Report</span>
                    {result.model && <span style={{ background: 'rgba(255,255,255,0.05)', border: '1px solid rgba(255,255,255,0.08)', color: '#6b7280', fontSize: '0.58rem', padding: '0.1rem 0.45rem', borderRadius: '0.3rem', fontWeight: 600 }}>{result.model}</span>}
                  </div>
                  <h2 style={{ fontSize: '1.35rem', fontWeight: 900, color: '#f0fdf4', margin: '0 0 0.6rem', letterSpacing: '-0.01em' }}>{result.crop}</h2>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.4rem' }}>
                    {result.district && <MetaChip icon="📍" text={result.district} />}
                    {result.conditions && <MetaChip icon="🌡️" text={`${result.conditions.temperature}°C · ${result.conditions.humidity}%`} color="#bfdbfe" />}
                    <MetaChip icon="🕐" text={new Date(result.analysis_time).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' })} />
                  </div>
                </div>

                <div style={{ textAlign: 'center', flexShrink: 0 }}>
                  <div style={{ fontSize: '0.6rem', color: '#6b7280', fontWeight: 800, textTransform: 'uppercase', letterSpacing: '0.08em', marginBottom: '0.5rem' }}>Pathogens</div>
                  <div style={{
                    width: '60px', height: '60px', borderRadius: '14px',
                    background: result.total_found > 0 ? 'rgba(239,68,68,0.1)' : 'rgba(34,197,94,0.1)',
                    border: result.total_found > 0 ? '1px solid rgba(239,68,68,0.3)' : '1px solid rgba(34,197,94,0.3)',
                    display: 'flex', alignItems: 'center', justifyContent: 'center',
                    boxShadow: result.total_found > 0 ? '0 0 20px rgba(239,68,68,0.15)' : '0 0 20px rgba(34,197,94,0.15)',
                  }}>
                    <span style={{ fontSize: '1.6rem', fontWeight: 900, color: result.total_found > 0 ? '#f87171' : '#4ade80' }}>{result.total_found}</span>
                  </div>
                </div>
              </div>

              {/* Detection Cards */}
              {result.detections.length > 0 ? (
                <div className="disease-card-enter">
                  {result.detections.map((d, i) => <DetectionCard key={i} d={d} index={i} />)}
                </div>
              ) : (
                <div style={{
                  background: 'linear-gradient(135deg, rgba(34,197,94,0.06), rgba(22,163,74,0.03))',
                  border: '1px solid rgba(34,197,94,0.2)', borderRadius: '1rem', padding: '3rem 2rem',
                  textAlign: 'center',
                }}>
                  <div style={{ fontSize: '3.5rem', marginBottom: '1rem' }}>✅</div>
                  <h3 style={{ fontSize: '1.2rem', fontWeight: 900, color: '#4ade80', marginBottom: '0.7rem' }}>Optimal Health Verified</h3>
                  <p style={{ fontSize: '0.88rem', color: 'rgba(134,239,172,0.7)', lineHeight: 1.75, maxWidth: '420px', margin: '0 auto' }}>
                    No significant pathogens or diseases detected based on your input parameters. Your crop appears healthy — maintain standard preventative care and monitoring.
                  </p>
                </div>
              )}

              {/* Disclaimer */}
              <div style={{ background: 'rgba(255,255,255,0.02)', border: '1px solid rgba(255,255,255,0.05)', borderRadius: '0.75rem', padding: '0.8rem 1rem', display: 'flex', alignItems: 'flex-start', gap: '0.65rem' }}>
                <span style={{ color: '#4b5563', fontSize: '0.85rem', flexShrink: 0 }}>ℹ️</span>
                <p style={{ fontSize: '0.75rem', color: '#4b5563', lineHeight: 1.65, margin: 0 }}>{result.disclaimer}</p>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Responsive overrides */}
      <style>{`
        @media (max-width: 900px) {
          .disease-grid { grid-template-columns: 1fr !important; }
          .disease-sticky { position: static !important; }
        }
      `}</style>
    </div>
  );
}

// ── Tiny helper components ─────────────────────────────────────────────────

function SectionTitle({ icon, label, color }: { icon: string; label: string; color: string }) {
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: '0.55rem' }}>
      <span style={{ width: '7px', height: '7px', borderRadius: '50%', background: color, boxShadow: `0 0 6px ${color}`, flexShrink: 0 }} />
      <span style={{ fontSize: '0.82rem', fontWeight: 800, color: '#e2e8d0', letterSpacing: '0.01em' }}>{icon} {label}</span>
    </div>
  );
}

function FieldLabel({ children }: { children: React.ReactNode }) {
  return <label style={{ display: 'block', fontSize: '0.7rem', color: '#6b7280', fontWeight: 700, marginBottom: '0.3rem', letterSpacing: '0.03em', textTransform: 'uppercase' }}>{children}</label>;
}

function SliderField({ label, value, unit, min, max, color, onChange }: {
  label: string; value: number; unit: string; min: number; max: number; color: string; onChange: (v: number) => void;
}) {
  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.45rem' }}>
        <span style={{ fontSize: '0.68rem', color: '#6b7280', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.05em' }}>{label}</span>
        <span style={{ fontSize: '0.72rem', color: '#e2e8d0', fontWeight: 800 }}>{value}<span style={{ color: '#6b7280', fontWeight: 500 }}>{unit}</span></span>
      </div>
      <input type="range" min={min} max={max} value={value} onChange={e => onChange(+e.target.value)}
        style={{ width: '100%', accentColor: color, cursor: 'pointer', height: '4px' }} />
    </div>
  );
}

function MetaChip({ icon, text, color = '#9ca3af' }: { icon: string; text: string; color?: string }) {
  return (
    <span style={{ display: 'inline-flex', alignItems: 'center', gap: '0.35rem', background: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.06)', borderRadius: '0.45rem', padding: '0.25rem 0.6rem', fontSize: '0.75rem', color }}>
      {icon} {text}
    </span>
  );
}

const selectStyle: React.CSSProperties = {
  width: '100%', background: 'rgba(0,0,0,0.3)', border: '1px solid rgba(34,197,94,0.15)',
  borderRadius: '0.55rem', padding: '0.6rem 0.8rem', color: '#e2e8d0',
  fontSize: '0.85rem', fontFamily: 'inherit', outline: 'none',
  transition: 'border 0.2s, box-shadow 0.2s',
};
