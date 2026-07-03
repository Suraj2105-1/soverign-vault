import re

def main():
    with open('frontend/src/App.tsx', 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. New Components Code
    new_components = """
/* ─────────────────────────────────────────
   LANDING PAGE (SOFTWARE DOWNLOAD)
───────────────────────────────────────── */
function LandingPage({ onBypass }: { onBypass: () => void }) {
  return (
    <div style={{ minHeight: '100vh', background: 'var(--bg-primary)', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', position: 'relative', overflow: 'hidden' }}>
      <div className="bg-layer bg-mesh" />
      <div className="bg-layer bg-beam" />
      <div className="bg-layer bg-noise" style={{ zIndex: 2 }} />
      <div style={{ position: 'relative', zIndex: 10, textAlign: 'center', maxWidth: 900, padding: 40 }}>
        <h1 style={{ fontSize: '3.5rem', fontWeight: 800, marginBottom: 20, background: 'linear-gradient(to right, #fff, #94a3b8)', WebkitBackgroundClip: 'text', color: 'transparent', letterSpacing: -1 }}>
          SovereignVault Node
        </h1>
        <p style={{ fontSize: '1.2rem', color: 'var(--text-secondary)', marginBottom: 60, lineHeight: 1.6 }}>
          The enterprise-grade zero-knowledge identity software suite. Run your own threshold node, issue privacy-preserving credentials, or verify proofs locally.
        </p>

        <div style={{ display: 'flex', gap: 30, justifyContent: 'center', marginBottom: 60 }}>
          <div className="p-card" style={{ flex: 1, padding: 30, border: '1px solid rgba(255,255,255,0.1)', background: 'rgba(15,23,42,0.6)' }}>
            <h3 style={{ fontSize: '1.4rem', color: '#fff', marginBottom: 10 }}>Enterprise Plan</h3>
            <p style={{ fontSize: '2rem', fontWeight: 700, color: '#38bdf8', marginBottom: 20 }}>$2,500<span style={{ fontSize: '1rem', color: '#64748b' }}>/mo</span></p>
            <ul style={{ listStyle: 'none', padding: 0, textAlign: 'left', color: '#94a3b8', fontSize: '0.9rem', lineHeight: 2, marginBottom: 30 }}>
              <li>✓ Unlimited credential issuance</li>
              <li>✓ 24/7 Priority support SLA</li>
              <li>✓ White-label wallet integration</li>
            </ul>
            <button className="btn btn-primary" style={{ width: '100%' }}>Select Plan</button>
          </div>
          <div className="p-card" style={{ flex: 1, padding: 30, border: '1px solid rgba(255,255,255,0.1)', background: 'rgba(15,23,42,0.6)' }}>
            <h3 style={{ fontSize: '1.4rem', color: '#fff', marginBottom: 10 }}>Basic Plan</h3>
            <p style={{ fontSize: '2rem', fontWeight: 700, color: '#10b981', marginBottom: 20 }}>$500<span style={{ fontSize: '1rem', color: '#64748b' }}>/mo</span></p>
            <ul style={{ listStyle: 'none', padding: 0, textAlign: 'left', color: '#94a3b8', fontSize: '0.9rem', lineHeight: 2, marginBottom: 30 }}>
              <li>✓ Up to 10k credentials/mo</li>
              <li>✓ Standard support</li>
              <li>✓ Shared validator nodes</li>
            </ul>
            <button className="btn btn-primary" style={{ width: '100%', background: 'transparent', border: '1px solid #10b981' }}>Select Plan</button>
          </div>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 20, alignItems: 'center' }}>
          <button className="btn btn-primary" style={{ padding: '16px 40px', fontSize: '1.1rem', borderRadius: 30, background: '#fff', color: '#000' }} onClick={() => alert('Downloading installer...')}>
            Download Software (Win/Mac/Linux)
          </button>
          <button onClick={onBypass} style={{ background: 'none', border: 'none', color: 'var(--text-muted)', fontSize: '0.85rem', textDecoration: 'underline', cursor: 'pointer', marginTop: 20 }}>
            Bypass to Web Portal (Testing Mode)
          </button>
        </div>
      </div>
    </div>
  );
}

/* ─────────────────────────────────────────
   GLOBAL ROLE SELECTION
───────────────────────────────────────── */
function MainRoleSelect({ onSelect }: { onSelect: (r: 'issuer' | 'holder' | 'verifier') => void }) {
  return (
    <div style={{ minHeight: '100vh', background: 'var(--bg-primary)', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', position: 'relative' }}>
      <div className="bg-layer bg-mesh" />
      <div className="bg-layer bg-noise" style={{ zIndex: 2 }} />
      <div style={{ position: 'relative', zIndex: 10, width: '100%', maxWidth: 1000, padding: 20 }}>
        <h2 style={{ textAlign: 'center', fontSize: '2rem', color: '#fff', marginBottom: 40, letterSpacing: -0.5 }}>Select Network Participation Mode</h2>
        <div style={{ display: 'flex', gap: 24 }}>
          
          <div className="p-card" style={{ flex: 1, padding: 40, cursor: 'pointer', textAlign: 'center', transition: 'all 0.3s', border: '1px solid rgba(14, 165, 233, 0.3)' }} onClick={() => onSelect('issuer')}
               onMouseEnter={(e) => e.currentTarget.style.transform = 'translateY(-5px)'} onMouseLeave={(e) => e.currentTarget.style.transform = 'translateY(0)'}>
            <Building size={48} color="#0ea5e9" style={{ margin: '0 auto 20px' }} />
            <h3 style={{ fontSize: '1.5rem', color: '#fff', marginBottom: 10 }}>ISSUER</h3>
            <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', lineHeight: 1.5 }}>Access the infrastructure and organization portals to issue credentials.</p>
          </div>

          <div className="p-card" style={{ flex: 1, padding: 40, cursor: 'pointer', textAlign: 'center', transition: 'all 0.3s', border: '1px solid rgba(255, 213, 79, 0.3)' }} onClick={() => onSelect('holder')}
               onMouseEnter={(e) => e.currentTarget.style.transform = 'translateY(-5px)'} onMouseLeave={(e) => e.currentTarget.style.transform = 'translateY(0)'}>
            <ShieldCheck size={48} color="#ffd54f" style={{ margin: '0 auto 20px' }} />
            <h3 style={{ fontSize: '1.5rem', color: '#fff', marginBottom: 10 }}>HOLDER</h3>
            <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', lineHeight: 1.5 }}>Access your private ZK wallet to manage credentials and generate proofs.</p>
          </div>

          <div className="p-card" style={{ flex: 1, padding: 40, cursor: 'pointer', textAlign: 'center', transition: 'all 0.3s', border: '1px solid rgba(16, 185, 129, 0.3)' }} onClick={() => onSelect('verifier')}
               onMouseEnter={(e) => e.currentTarget.style.transform = 'translateY(-5px)'} onMouseLeave={(e) => e.currentTarget.style.transform = 'translateY(0)'}>
            <CheckCircle size={48} color="#10b981" style={{ margin: '0 auto 20px' }} />
            <h3 style={{ fontSize: '1.5rem', color: '#fff', marginBottom: 10 }}>VERIFIER</h3>
            <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', lineHeight: 1.5 }}>Request and verify zero-knowledge proofs from credential holders.</p>
          </div>

        </div>
      </div>
    </div>
  );
}

/* ─────────────────────────────────────────
   ISSUER FLOW (INFRA vs ORG)
───────────────────────────────────────── */
function IssuerFlow({ onSelect, onBack }: { onSelect: (r: Role) => void, onBack: () => void }) {
  const [tab, setTab] = useState<'infra' | 'org'>('org');
  const [selectedOrg, setSelectedOrg] = useState<Role | null>(null);
  
  // Form state
  const [orgName, setOrgName] = useState('');
  const [orgId, setOrgId] = useState('');
  const [subCode, setSubCode] = useState('');
  const [error, setError] = useState('');

  const handleLogin = (e: React.FormEvent) => {
    e.preventDefault();
    if (!orgName || !orgId || !subCode) {
      setError('All fields are required.');
      return;
    }
    if (subCode !== 'sv-issuer-2026') {
      setError('Invalid Subscription Code.');
      return;
    }
    if (selectedOrg) onSelect(selectedOrg);
  };

  const orgRoles = roles.filter(r => !['admin', 'holder', 'verifier'].includes(r.key));

  return (
    <div style={{ minHeight: '100vh', background: 'var(--bg-primary)', display: 'flex', flexDirection: 'column', alignItems: 'center', position: 'relative', paddingTop: 60 }}>
      <div className="bg-layer bg-mesh" />
      <div className="bg-layer bg-noise" style={{ zIndex: 2 }} />
      
      <div style={{ position: 'relative', zIndex: 10, width: '100%', maxWidth: 1000, padding: 20 }}>
        <button onClick={onBack} className="btn" style={{ background: 'transparent', color: 'var(--text-muted)', marginBottom: 20, display: 'flex', alignItems: 'center', gap: 8 }}>
          <ArrowRight size={14} style={{ transform: 'rotate(180deg)' }} /> Back to Main Menu
        </button>

        <div style={{ display: 'flex', gap: 10, marginBottom: 40, background: 'rgba(255,255,255,0.03)', padding: 6, borderRadius: 12, width: 'fit-content' }}>
          <button className={`btn ${tab === 'infra' ? 'btn-primary' : ''}`} style={{ background: tab === 'infra' ? '#0ea5e9' : 'transparent', color: tab === 'infra' ? '#fff' : 'var(--text-muted)', border: 'none' }} onClick={() => setTab('infra')}>Infrastructure System</button>
          <button className={`btn ${tab === 'org' ? 'btn-primary' : ''}`} style={{ background: tab === 'org' ? '#0ea5e9' : 'transparent', color: tab === 'org' ? '#fff' : 'var(--text-muted)', border: 'none' }} onClick={() => setTab('org')}>Organization Portal</button>
        </div>

        {tab === 'infra' && (
          <div className="p-card" style={{ maxWidth: 600, padding: 40, border: '1px solid rgba(255, 106, 0, 0.3)' }}>
            <h2 style={{ fontSize: '1.8rem', color: '#fff', marginBottom: 16 }}>DKG Threshold Node</h2>
            <p style={{ color: 'var(--text-secondary)', marginBottom: 30, lineHeight: 1.6 }}>Initialize the Decentralized Key Generation network and act as the core cryptographic infrastructure operator.</p>
            <button className="btn btn-primary" style={{ background: '#ff6a00', color: '#fff', width: '100%', height: 50, fontSize: '1.1rem' }} onClick={() => onSelect('admin')}>
              Activate DKG Infrastructure
            </button>
          </div>
        )}

        {tab === 'org' && !selectedOrg && (
          <div>
            <h2 style={{ fontSize: '1.5rem', color: '#fff', marginBottom: 24 }}>Select Organization Sector</h2>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(220px, 1fr))', gap: 16 }}>
              {orgRoles.map(r => (
                <div key={r.key} className="p-card" style={{ padding: 20, cursor: 'pointer', border: `1px solid ${r.accent}40`, transition: 'all 0.2s' }}
                     onClick={() => setSelectedOrg(r.key)}
                     onMouseEnter={(e) => { e.currentTarget.style.transform = 'translateY(-3px)'; e.currentTarget.style.borderColor = r.accent; }}
                     onMouseLeave={(e) => { e.currentTarget.style.transform = 'translateY(0)'; e.currentTarget.style.borderColor = `${r.accent}40`; }}>
                  <div style={{ color: r.accent, marginBottom: 12 }}>{r.icon}</div>
                  <h4 style={{ color: '#fff', fontSize: '1.1rem', marginBottom: 4 }}>{r.label || r.title}</h4>
                  <p style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}>{r.subtitle}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        {tab === 'org' && selectedOrg && (
          <div className="p-card" style={{ maxWidth: 450, padding: 40, margin: '0 auto', border: `1px solid ${roles.find(r=>r.key===selectedOrg)?.accent}60` }}>
            <button onClick={() => setSelectedOrg(null)} style={{ background: 'none', border: 'none', color: 'var(--text-muted)', marginBottom: 20, cursor: 'pointer', fontSize: '0.8rem' }}>← Change Sector</button>
            <div style={{ color: roles.find(r=>r.key===selectedOrg)?.accent, marginBottom: 20, display: 'flex', justifyContent: 'center' }}>
              {roles.find(r=>r.key===selectedOrg)?.icon}
            </div>
            <h2 style={{ fontSize: '1.5rem', color: '#fff', marginBottom: 30, textAlign: 'center' }}>{roles.find(r=>r.key===selectedOrg)?.title} Login</h2>
            
            <form onSubmit={handleLogin}>
              <div className="form-group" style={{ marginBottom: 20 }}>
                <label className="form-label">Organization Name (e.g. Stanford Univ)</label>
                <input className="form-input" value={orgName} onChange={e=>setOrgName(e.target.value)} required />
              </div>
              <div className="form-group" style={{ marginBottom: 20 }}>
                <label className="form-label">Organization ID (Tax ID / Registration)</label>
                <input className="form-input" value={orgId} onChange={e=>setOrgId(e.target.value)} required />
              </div>
              <div className="form-group" style={{ marginBottom: 30 }}>
                <label className="form-label">Paid Subscription Auth Code</label>
                <input type="password" className="form-input" value={subCode} onChange={e=>setSubCode(e.target.value)} required />
              </div>
              {error && <div style={{ color: '#ef4444', marginBottom: 20, fontSize: '0.85rem', textAlign: 'center' }}>{error}</div>}
              <button type="submit" className="btn btn-primary" style={{ width: '100%', background: roles.find(r=>r.key===selectedOrg)?.accent, height: 46 }}>
                Authenticate Node
              </button>
            </form>
          </div>
        )}

      </div>
    </div>
  );
}

/* ─────────────────────────────────────────
   VERIFIER FLOW
───────────────────────────────────────── */
function VerifierFlow({ onSelect, onBack }: { onSelect: (r: Role) => void, onBack: () => void }) {
  const verifierTypes = [
    { name: 'Airlines / TSA', icon: <Plane size={32} />, color: '#14b8a6' },
    { name: 'Bank / Lender', icon: <Landmark size={32} />, color: '#0ea5e9' },
    { name: 'Employer / HR', icon: <Briefcase size={32} />, color: '#8b5cf6' },
    { name: 'Bar / Club / Age Restricted', icon: <ShieldAlert size={32} />, color: '#f43f5e' },
    { name: 'Custom Application', icon: <Layers size={32} />, color: '#10b981' }
  ];

  return (
    <div style={{ minHeight: '100vh', background: 'var(--bg-primary)', display: 'flex', flexDirection: 'column', alignItems: 'center', position: 'relative', paddingTop: 60 }}>
      <div className="bg-layer bg-mesh" />
      <div className="bg-layer bg-noise" style={{ zIndex: 2 }} />
      
      <div style={{ position: 'relative', zIndex: 10, width: '100%', maxWidth: 800, padding: 20 }}>
        <button onClick={onBack} className="btn" style={{ background: 'transparent', color: 'var(--text-muted)', marginBottom: 40, display: 'flex', alignItems: 'center', gap: 8 }}>
          <ArrowRight size={14} style={{ transform: 'rotate(180deg)' }} /> Back to Main Menu
        </button>

        <h2 style={{ fontSize: '2rem', color: '#fff', marginBottom: 10 }}>Specify Verifier Type</h2>
        <p style={{ color: 'var(--text-secondary)', marginBottom: 40 }}>Who are you verifying credentials for?</p>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))', gap: 16 }}>
          {verifierTypes.map(v => (
            <div key={v.name} className="p-card" style={{ padding: 30, cursor: 'pointer', border: `1px solid ${v.color}40`, textAlign: 'center', transition: 'all 0.2s' }}
                 onClick={() => onSelect('verifier')}
                 onMouseEnter={(e) => { e.currentTarget.style.transform = 'translateY(-3px)'; e.currentTarget.style.borderColor = v.color; }}
                 onMouseLeave={(e) => { e.currentTarget.style.transform = 'translateY(0)'; e.currentTarget.style.borderColor = `${v.color}40`; }}>
              <div style={{ color: v.color, marginBottom: 16 }}>{v.icon}</div>
              <h4 style={{ color: '#fff', fontSize: '1rem' }}>{v.name}</h4>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
"""

    # Locate the old RoleSelect function block to remove it
    start_idx = content.find("function RoleSelect({ onSelect }:")
    if start_idx == -1:
        print("Could not find RoleSelect.")
        return
        
    # The RoleSelect function ends just before "export default function App()"
    end_idx = content.find("export default function App()")
    
    if end_idx == -1:
        print("Could not find App component.")
        return

    # Replace the old RoleSelect block with the new components
    content = content[:start_idx] + new_components + content[end_idx:]

    # 2. Update the App component state and render logic
    app_top = """export default function App() {
  const [appStage, setAppStage] = useState<'landing' | 'role-selection' | 'issuer-flow' | 'verifier-flow' | 'app'>('landing');
  const [role, setRole] = useState<Role | null>(null);"""
  
    content = re.sub(r"export default function App\(\) \{\s*const \[role, setRole\] = useState<Role \| null>\(null\);", app_top, content, count=1)

    # Replace the old render condition: `if (!role) return <div data-theme={role}><RoleSelect onSelect={handleSelectRole} /></div>;`
    render_logic = """
  if (appStage === 'landing') return <LandingPage onBypass={() => setAppStage('role-selection')} />;
  if (appStage === 'role-selection') return <MainRoleSelect onSelect={(r) => {
     if (r === 'holder') { setRole('holder'); handleSelectRole('holder'); setAppStage('app'); }
     if (r === 'issuer') setAppStage('issuer-flow');
     if (r === 'verifier') setAppStage('verifier-flow');
  }} />;
  if (appStage === 'issuer-flow') return <IssuerFlow onSelect={(r) => { setRole(r); handleSelectRole(r); setAppStage('app'); }} onBack={() => setAppStage('role-selection')} />;
  if (appStage === 'verifier-flow') return <VerifierFlow onSelect={(r) => { setRole(r); handleSelectRole(r); setAppStage('app'); }} onBack={() => setAppStage('role-selection')} />;

  if (!role) return null;
"""
    content = re.sub(r"if \(\!role\) return <div data-theme=\{role\}><RoleSelect onSelect=\{handleSelectRole\} /></div>;", render_logic, content, count=1)

    with open('frontend/src/App.tsx', 'w', encoding='utf-8') as f:
        f.write(content)

if __name__ == '__main__':
    main()
