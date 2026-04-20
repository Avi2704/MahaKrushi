'use client';
import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { useState, useEffect, useRef } from 'react';
import { useAuth } from '@/lib/AuthContext';

const nav = [
  { href: '/dashboard',               icon: '🏠', label: 'Dashboard'    },
  { href: '/dashboard/weather',       icon: '🌦️', label: 'Weather'      },
  { href: '/dashboard/satellite',     icon: '🛰️', label: 'Satellite'    },
  { href: '/dashboard/disease',       icon: '🔬', label: 'Disease AI'   },
  { href: '/dashboard/mandi',         icon: '📊', label: 'Mandi'        },
  { href: '/dashboard/advisory',      icon: '🌱', label: 'Advisory'     },
  { href: '/dashboard/pest',          icon: '🐛', label: 'Pest'         },
  { href: '/dashboard/assistant',     icon: '🤖', label: 'AI Chat'      },
  { href: '/dashboard/labs',          icon: '🧪', label: 'Labs'         },
  { href: '/dashboard/equipment',     icon: '🚜', label: 'Equipment'    },
  { href: '/dashboard/storage',       icon: '❄️', label: 'Storage'      },
  { href: '/dashboard/infra-map',     icon: '🗺️', label: 'Infra Map'   },
  { href: '/dashboard/calendar',      icon: '📅', label: 'Calendar'     },
  { href: '/dashboard/profile',       icon: '👨‍🌾', label: 'Profile'      },
];

const bottomNav = [
  { href: '/dashboard',           icon: '🏠', label: 'Home'    },
  { href: '/dashboard/weather',   icon: '🌦️', label: 'Weather' },
  { href: '/dashboard/mandi',     icon: '📊', label: 'Mandi'   },
  { href: '/dashboard/disease',   icon: '🔬', label: 'Disease' },
  { href: '/dashboard/assistant', icon: '🤖', label: 'AI'      },
];

// ─── Loading screen ─────────────────────────────────────────────────────────
function LoadingScreen() {
  return (
    <div style={{
      minHeight: '100vh', background: '#0a0f0a',
      display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: '1.5rem'
    }}>
      <span style={{ fontSize: '3rem' }}>🌾</span>
      <div style={{
        width: '40px', height: '40px', borderRadius: '50%',
        border: '3px solid rgba(34,197,94,0.2)', borderTopColor: '#22c55e',
        animation: 'spin 0.8s linear infinite'
      }} />
      <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>
      <p style={{ color: '#4b5563', fontSize: '0.85rem' }}>Loading MahaKrushi AI…</p>
    </div>
  );
}

// ─── Layout ─────────────────────────────────────────────────────────────────
export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const { user, loading, logout } = useAuth();
  const router   = useRouter();
  const pathname = usePathname();

  const [collapsed,   setCollapsed]   = useState(false);
  const [mobileOpen,  setMobileOpen]  = useState(false);

  const redirected = useRef(false);

  // ── Single auth guard — runs only once loading is done ──────────────────
  useEffect(() => {
    if (loading) return;
    if (!user && !redirected.current) {
      redirected.current = true;
      router.replace('/auth');
    }
  }, [loading, user]);

  // ── Show spinner while session is resolving ─────────────────────────────
  if (loading)        return <LoadingScreen />;
  // ── Show nothing while redirect is in-flight ────────────────────────────
  if (!user)          return null;

  const isActive = (href: string) =>
    href === '/dashboard' ? pathname === href : pathname.startsWith(href);

  const handleLogout = async () => {
    await logout();
    router.replace('/auth');
  };

  return (
    <div style={{ display: 'flex', minHeight: '100vh', background: '#0a0f0a', position: 'relative' }}>

      {/* ── Desktop Sidebar ─────────────────────────────────────────────── */}
      <aside
        className="dash-sidebar"
        style={{
          width: collapsed ? '64px' : '225px', minHeight: '100vh',
          background: 'rgba(13,26,14,0.98)', borderRight: '1px solid rgba(34,197,94,0.12)',
          display: 'flex', flexDirection: 'column', transition: 'width 0.3s ease',
          position: 'sticky', top: 0, height: '100vh', overflow: 'hidden', flexShrink: 0, zIndex: 50,
        }}
      >
        {/* Logo */}
        <div style={{ padding: '1rem', borderBottom: '1px solid rgba(34,197,94,0.1)', display: 'flex', alignItems: 'center', gap: '0.75rem', minHeight: '64px' }}>
          <span style={{ fontSize: '1.6rem', flexShrink: 0 }}>🌾</span>
          {!collapsed && (
            <div>
              <div style={{ fontSize: '0.95rem', fontWeight: 800, color: '#22c55e', lineHeight: 1.1 }}>MahaKrushi</div>
              <div style={{ fontSize: '0.6rem', color: '#4b5563' }}>AI Platform</div>
            </div>
          )}
          <button onClick={() => setCollapsed(c => !c)}
            style={{ marginLeft: 'auto', background: 'none', border: 'none', color: '#6b7280', cursor: 'pointer', fontSize: '1.1rem', flexShrink: 0 }}>
            {collapsed ? '→' : '←'}
          </button>
        </div>

        {/* Nav items */}
        <nav style={{ flex: 1, overflowY: 'auto', padding: '0.5rem', scrollbarWidth: 'thin' }}>
          {nav.map(item => (
            <Link key={item.href} href={item.href} style={{ textDecoration: 'none' }}>
              <div style={{
                display: 'flex', alignItems: 'center', gap: '0.65rem',
                padding: collapsed ? '0.7rem' : '0.65rem 0.85rem',
                borderRadius: '0.65rem', marginBottom: '0.15rem', cursor: 'pointer', transition: 'all 0.2s',
                background:    isActive(item.href) ? 'rgba(34,197,94,0.12)' : 'transparent',
                borderLeft:    isActive(item.href) ? '2px solid #22c55e'    : '2px solid transparent',
                color:         isActive(item.href) ? '#22c55e'               : '#6b7280',
                justifyContent: collapsed ? 'center' : 'flex-start',
              }}>
                <span style={{ fontSize: '1.1rem', flexShrink: 0 }}>{item.icon}</span>
                {!collapsed && <span style={{ fontSize: '0.85rem', fontWeight: isActive(item.href) ? 600 : 500, whiteSpace: 'nowrap' }}>{item.label}</span>}
              </div>
            </Link>
          ))}
        </nav>

        {/* User card */}
        {!collapsed && (
          <div style={{ padding: '1rem', borderTop: '1px solid rgba(34,197,94,0.1)' }}>
            <div style={{ background: 'linear-gradient(135deg,rgba(22,163,74,0.1),rgba(21,128,61,0.05))', border: '1px solid rgba(34,197,94,0.2)', borderRadius: '0.75rem', padding: '0.65rem 0.85rem' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem' }}>
                <span style={{ fontSize: '1.2rem' }}>👨‍🌾</span>
                <div style={{ overflow: 'hidden' }}>
                  <div style={{ fontSize: '0.85rem', color: '#e2e8d0', fontWeight: 600, whiteSpace: 'nowrap', textOverflow: 'ellipsis', overflow: 'hidden' }}>{user.full_name || 'Farmer'}</div>
                  <div style={{ fontSize: '0.65rem', color: '#10b981', textTransform: 'capitalize' }}>{user.role || 'farmer'}</div>
                </div>
              </div>
              <button onClick={handleLogout}
                style={{ width: '100%', background: 'rgba(239,68,68,0.1)', border: '1px solid rgba(239,68,68,0.3)', color: '#ef4444', padding: '0.4rem', borderRadius: '0.4rem', fontSize: '0.75rem', fontWeight: 600, cursor: 'pointer' }}>
                Logout 🚪
              </button>
            </div>
          </div>
        )}
      </aside>

      {/* ── Mobile drawer backdrop ───────────────────────────────────────── */}
      {mobileOpen && (
        <div onClick={() => setMobileOpen(false)}
          style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.6)', zIndex: 200 }} />
      )}

      {/* ── Mobile slide-out drawer ──────────────────────────────────────── */}
      <aside style={{
        position: 'fixed', top: 0, left: 0, bottom: 0, width: '260px',
        background: 'rgba(13,26,14,0.99)', borderRight: '1px solid rgba(34,197,94,0.2)',
        zIndex: 210, display: 'flex', flexDirection: 'column', overflowY: 'auto',
        transform: mobileOpen ? 'translateX(0)' : 'translateX(-100%)',
        transition: 'transform 0.3s ease',
      }}>
        <div style={{ padding: '1rem', borderBottom: '1px solid rgba(34,197,94,0.1)', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
            <span style={{ fontSize: '1.6rem' }}>🌾</span>
            <div style={{ fontSize: '0.95rem', fontWeight: 800, color: '#22c55e' }}>MahaKrushi AI</div>
          </div>
          <button onClick={() => setMobileOpen(false)}
            style={{ background: 'none', border: 'none', color: '#6b7280', fontSize: '1.4rem', cursor: 'pointer', lineHeight: 1 }}>✕</button>
        </div>
        <nav style={{ flex: 1, padding: '0.5rem' }}>
          {nav.map(item => (
            <Link key={item.href} href={item.href} onClick={() => setMobileOpen(false)} style={{ textDecoration: 'none' }}>
              <div style={{
                display: 'flex', alignItems: 'center', gap: '0.75rem',
                padding: '0.75rem 1rem', borderRadius: '0.65rem', marginBottom: '0.15rem',
                background:  isActive(item.href) ? 'rgba(34,197,94,0.12)' : 'transparent',
                borderLeft:  isActive(item.href) ? '2px solid #22c55e'    : '2px solid transparent',
                color:       isActive(item.href) ? '#22c55e'               : '#6b7280',
              }}>
                <span style={{ fontSize: '1.15rem' }}>{item.icon}</span>
                <span style={{ fontSize: '0.9rem', fontWeight: isActive(item.href) ? 600 : 500 }}>{item.label}</span>
              </div>
            </Link>
          ))}
        </nav>
        <div style={{ padding: '1rem', borderTop: '1px solid rgba(34,197,94,0.1)' }}>
          <div style={{ fontSize: '0.82rem', color: '#9ca3af', marginBottom: '0.5rem' }}>👨‍🌾 {user.full_name}</div>
          <button onClick={handleLogout}
            style={{ width: '100%', background: 'rgba(239,68,68,0.1)', border: '1px solid rgba(239,68,68,0.3)', color: '#ef4444', padding: '0.6rem', borderRadius: '0.5rem', fontSize: '0.85rem', fontWeight: 600, cursor: 'pointer' }}>
            Logout 🚪
          </button>
        </div>
      </aside>

      {/* ── Main content ─────────────────────────────────────────────────── */}
      <main style={{ flex: 1, minHeight: '100vh', overflowX: 'hidden', display: 'flex', flexDirection: 'column' }} className="dash-main">

        {/* Desktop top bar */}
        <div className="dash-topbar" style={{
          background: 'rgba(13,26,14,0.8)', borderBottom: '1px solid rgba(34,197,94,0.1)',
          padding: '0 1.5rem', height: '56px', display: 'flex', alignItems: 'center',
          justifyContent: 'space-between', position: 'sticky', top: 0, zIndex: 40,
          backdropFilter: 'blur(8px)', flexShrink: 0,
        }}>
          <div style={{ fontSize: '0.85rem', color: '#6b7280' }}>
            <Link href="/" style={{ color: '#22c55e', textDecoration: 'none' }}>Home</Link>
            {' / '}
            <span style={{ color: '#9ca3af' }}>
              {pathname.split('/').filter(Boolean).join(' / ') || 'Dashboard'}
            </span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
            <span style={{ background: 'rgba(34,197,94,0.1)', color: '#22c55e', padding: '0.25rem 0.75rem', borderRadius: '9999px', fontSize: '0.75rem', fontWeight: 600 }}>🔴 Live</span>
            <span style={{ color: '#6b7280', fontSize: '0.8rem' }}>👨‍🌾 {user.full_name?.split(' ')[0]}</span>
          </div>
        </div>

        {/* Mobile top bar */}
        <div className="mobile-top-bar">
          <button onClick={() => setMobileOpen(true)}
            style={{ background: 'rgba(34,197,94,0.1)', border: '1px solid rgba(34,197,94,0.25)', color: '#22c55e', width: '38px', height: '38px', borderRadius: '0.5rem', cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '1.2rem', flexShrink: 0 }}>
            ☰
          </button>
          <div style={{ fontSize: '1rem', fontWeight: 800, color: '#22c55e' }}>🌾 MahaKrushi AI</div>
          <Link href="/dashboard/profile"
            style={{ background: 'rgba(34,197,94,0.1)', border: '1px solid rgba(34,197,94,0.25)', color: '#22c55e', width: '38px', height: '38px', borderRadius: '0.5rem', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '1.1rem', textDecoration: 'none' }}>
            👨‍🌾
          </Link>
        </div>

        {/* Page content */}
        <div style={{ padding: '1.5rem', flex: 1 }} className="dash-content">
          {children}
        </div>
      </main>

      {/* ── Mobile bottom nav ────────────────────────────────────────────── */}
      <nav className="mobile-bottom-nav">
        {bottomNav.map(item => (
          <Link key={item.href} href={item.href} className={isActive(item.href) ? 'active' : ''}>
            <span className="icon">{item.icon}</span>
            {item.label}
          </Link>
        ))}
        <button
          onClick={() => setMobileOpen(true)}
          style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '0.2rem', color: '#6b7280', background: 'none', border: 'none', cursor: 'pointer', fontSize: '0.6rem', fontWeight: 500, padding: '0.4rem 0.5rem', minWidth: '48px' }}>
          <span style={{ fontSize: '1.3rem' }}>☰</span>
          More
        </button>
      </nav>
    </div>
  );
}
