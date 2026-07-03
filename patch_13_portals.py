import os
import re

app_tsx_path = 'frontend/src/App.tsx'

with open(app_tsx_path, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Expand imports for all needed icons
imports_old = """  QrCode, ScanLine, Copy, Building
} from 'lucide-react';"""
imports_new = """  QrCode, ScanLine, Copy, Building, 
  Landmark, Briefcase, Home, Plane, ShieldAlert, Bitcoin, Radio, Gamepad2, Scale, ShoppingBag
} from 'lucide-react';"""
content = content.replace(imports_old, imports_new)

# 2. Expand Role Type
type_role_old = "type Role = 'admin' | 'enterprise' | 'holder' | 'verifier';"
type_role_new = "type Role = 'admin' | 'holder' | 'verifier' | 'edu' | 'med' | 'finance' | 'gov' | 'hr' | 'realestate' | 'travel' | 'insurance' | 'web3' | 'telecom' | 'gaming' | 'legal' | 'retail';"
content = content.replace(type_role_old, type_role_new)

# 3. Expand roles array
roles_array_old_match = re.search(r"const roles:.*?\];", content, re.DOTALL)
if roles_array_old_match:
    roles_array_new = """const roles: { key: Role; title: string; subtitle: string; description: string; tabs: string[]; accent: string; icon: React.ReactNode }[] = [
  { key: 'admin', title: 'System Admin', subtitle: 'Infrastructure', description: 'Manage the DKG threshold ceremony.', tabs: ['Dashboard', 'DKG Ceremony'], accent: '#ff6a00', icon: <Cpu size={28} /> },
  { key: 'holder', title: 'Credential Holder', subtitle: 'Identity Owner', description: 'Access your private credential wallet.', tabs: ['ZK Wallet'], accent: '#ffd54f', icon: <ShieldCheck size={28} /> },
  { key: 'verifier', title: 'Relying Party', subtitle: 'Proof Verifier', description: 'Receive and verify zero-knowledge proofs.', tabs: ['Verifier Portal'], accent: '#10b981', icon: <CheckCircle size={28} /> },
  
  { key: 'edu', title: 'University Portal', subtitle: 'Education', description: 'Issue Verifiable Credentials for degrees.', tabs: ['DID Registry', 'Issuer Dashboard'], accent: '#fbbf24', icon: <FileSignature size={28} /> },
  { key: 'med', title: 'Hospital Portal', subtitle: 'Healthcare', description: 'Issue HIPAA-compliant zero-knowledge health records.', tabs: ['DID Registry', 'Issuer Dashboard'], accent: '#ef4444', icon: <Activity size={28} /> },
  { key: 'finance', title: 'Banking Portal', subtitle: 'Finance', description: 'Issue secure financial passports.', tabs: ['DID Registry', 'Issuer Dashboard'], accent: '#0ea5e9', icon: <IdCard size={28} /> },
  { key: 'gov', title: 'Government Portal', subtitle: 'Identity', description: 'Issue National IDs and clearances.', tabs: ['DID Registry', 'Issuer Dashboard'], accent: '#6366f1', icon: <Landmark size={28} /> },
  { key: 'hr', title: 'Employment Portal', subtitle: 'Human Resources', description: 'Issue employment and salary records.', tabs: ['DID Registry', 'Issuer Dashboard'], accent: '#8b5cf6', icon: <Briefcase size={28} /> },
  { key: 'realestate', title: 'Housing Portal', subtitle: 'Real Estate', description: 'Issue property deeds and rental histories.', tabs: ['DID Registry', 'Issuer Dashboard'], accent: '#f97316', icon: <Home size={28} /> },
  { key: 'travel', title: 'Immigration Portal', subtitle: 'Travel', description: 'Issue secure visa and travel documents.', tabs: ['DID Registry', 'Issuer Dashboard'], accent: '#14b8a6', icon: <Plane size={28} /> },
  { key: 'insurance', title: 'Provider Portal', subtitle: 'Insurance', description: 'Issue health and property policies.', tabs: ['DID Registry', 'Issuer Dashboard'], accent: '#f43f5e', icon: <ShieldAlert size={28} /> },
  { key: 'web3', title: 'DeFi Portal', subtitle: 'Web3', description: 'Issue Proof of Humanity and on-chain credit.', tabs: ['DID Registry', 'Issuer Dashboard'], accent: '#8b5cf6', icon: <Bitcoin size={28} /> },
  { key: 'telecom', title: 'Utilities Portal', subtitle: 'Telecom', description: 'Issue utility bills and account standings.', tabs: ['DID Registry', 'Issuer Dashboard'], accent: '#06b6d4', icon: <Radio size={28} /> },
  { key: 'gaming', title: 'Metaverse Portal', subtitle: 'Gaming', description: 'Issue gamer profiles and achievements.', tabs: ['DID Registry', 'Issuer Dashboard'], accent: '#10b981', icon: <Gamepad2 size={28} /> },
  { key: 'legal', title: 'Notary Portal', subtitle: 'Legal', description: 'Issue notary certificates and PoA.', tabs: ['DID Registry', 'Issuer Dashboard'], accent: '#64748b', icon: <Scale size={28} /> },
  { key: 'retail', title: 'Commerce Portal', subtitle: 'Retail', description: 'Issue VIP memberships and receipts.', tabs: ['DID Registry', 'Issuer Dashboard'], accent: '#ec4899', icon: <ShoppingBag size={28} /> },
];"""
    content = content.replace(roles_array_old_match.group(0), roles_array_new)

# 4. Expand CREDENTIALS
creds_old_match = re.search(r"const CREDENTIALS.*?};", content, re.DOTALL)
if creds_old_match:
    creds_new = """const CREDENTIALS: Record<Role, { username: string; password: string }> = {
  admin:   { username: 'admin',   password: 'sv-admin-2026'   },
  holder:  { username: 'holder',  password: 'sv-holder-2026'  },
  verifier:{ username: 'verifier',password: 'sv-verifier-2026'},
  edu:     { username: 'edu',     password: 'sv-issuer-2026' },
  med:     { username: 'med',     password: 'sv-issuer-2026' },
  finance: { username: 'finance', password: 'sv-issuer-2026' },
  gov:     { username: 'gov',     password: 'sv-issuer-2026' },
  hr:      { username: 'hr',      password: 'sv-issuer-2026' },
  realestate: { username: 'realestate', password: 'sv-issuer-2026' },
  travel:  { username: 'travel',  password: 'sv-issuer-2026' },
  insurance: { username: 'insurance', password: 'sv-issuer-2026' },
  web3:    { username: 'web3',    password: 'sv-issuer-2026' },
  telecom: { username: 'telecom', password: 'sv-issuer-2026' },
  gaming:  { username: 'gaming',  password: 'sv-issuer-2026' },
  legal:   { username: 'legal',   password: 'sv-issuer-2026' },
  retail:  { username: 'retail',  password: 'sv-issuer-2026' },
};"""
    content = content.replace(creds_old_match.group(0), creds_new)

# 5. Fix Login Groups in RoleSelect
login_groups_old = """              {[
                { title: "Infrastructure", roles: roles.filter(r => r.key === 'admin') },
                { title: "Credential Issuers", roles: roles.filter(r => r.key === 'enterprise') },
                { title: "Network Participants", roles: roles.filter(r => r.key === 'holder' || r.key === 'verifier') }
              ].map((group, gIdx) => ("""
login_groups_new = """              {[
                { title: "Infrastructure", roles: roles.filter(r => r.key === 'admin') },
                { title: "Network Participants", roles: roles.filter(r => r.key === 'holder' || r.key === 'verifier') },
                { title: "Identity & Specialized Issuers", roles: roles.filter(r => ['gov', 'hr', 'travel', 'legal', 'med', 'edu'].includes(r.key)) },
                { title: "Commerce & Finance Issuers", roles: roles.filter(r => ['finance', 'realestate', 'insurance', 'web3', 'telecom', 'gaming', 'retail'].includes(r.key)) }
              ].map((group, gIdx) => ("""
content = content.replace(login_groups_old, login_groups_new)

# 6. Fix handleSelectRole mapping
handle_select_old = """  const handleSelectRole = (r: Role) => {
    setRole(r);
    if (r === 'admin')  setActiveTab('dashboard');
    if (r === 'enterprise') setActiveTab('did');
    if (r === 'holder') setActiveTab('prover');
    if (r === 'verifier') setActiveTab('verifier');
  };"""
handle_select_new = """  const handleSelectRole = (r: Role) => {
    setRole(r);
    if (r === 'admin')  setActiveTab('dashboard');
    if (['edu', 'med', 'finance', 'gov', 'hr', 'realestate', 'travel', 'insurance', 'web3', 'telecom', 'gaming', 'legal', 'retail'].includes(r)) setActiveTab('did');
    if (r === 'holder') setActiveTab('prover');
    if (r === 'verifier') setActiveTab('verifier');
  };"""
content = content.replace(handle_select_old, handle_select_new)

# 7. Update allNavItems and navItems logic
all_nav_items_old_match = re.search(r"const allNavItems.*?\];", content, re.DOTALL)
if all_nav_items_old_match:
    issuers = "['edu', 'med', 'finance', 'gov', 'hr', 'realestate', 'travel', 'insurance', 'web3', 'telecom', 'gaming', 'legal', 'retail']"
    all_nav_items_new = f"""  const allNavItems: {{ key: Tab; label: string; icon: React.ReactNode; roles: Role[] }}[] = [
    {{ key: 'dashboard', label: 'Dashboard',        icon: <LayoutDashboard size={{15}} />, roles: ['admin'] }},
    {{ key: 'dkg',       label: 'DKG Ceremony',      icon: <KeyRound size={{15}} />,        roles: ['admin'] }},
    {{ key: 'did',       label: 'DID Registry',      icon: <IdCard size={{15}} />,          roles: {issuers} }},
    {{ key: 'issuer',    label: 'Issuer Dashboard',  icon: <Building size={{15}} />,        roles: {issuers} }},
    {{ key: 'prover',    label: 'ZK Wallet',         icon: <ShieldCheck size={{15}} />,     roles: ['holder'] }},
    {{ key: 'verifier',  label: 'Verifier Portal',   icon: <CheckCircle size={{15}} />,     roles: ['verifier'] }},
  ];"""
    content = content.replace(all_nav_items_old_match.group(0), all_nav_items_new)

# 8. Expand roleConfig array map
role_config_old_match = re.search(r"const roleConfig.*?};", content, re.DOTALL)
if role_config_old_match:
    role_config_new = """  const roleConfig: Record<Role, { label: string; color: string }> = {
    admin:      { label: 'System Admin', color: 'var(--accent-lava)' },
    holder:     { label: 'Holder',       color: 'var(--accent-gold)' },
    verifier:   { label: 'Relying Party',color: 'var(--accent-emerald)' },
    edu:        { label: 'University',   color: 'var(--accent-amber)' },
    med:        { label: 'Hospital',     color: '#ef4444' },
    finance:    { label: 'Bank',         color: '#0ea5e9' },
    gov:        { label: 'Government',   color: '#6366f1' },
    hr:         { label: 'HR Dept',      color: '#8b5cf6' },
    realestate: { label: 'Real Estate',  color: '#f97316' },
    travel:     { label: 'Immigration',  color: '#14b8a6' },
    insurance:  { label: 'Insurance',    color: '#f43f5e' },
    web3:       { label: 'Web3 DAO',     color: '#8b5cf6' },
    telecom:    { label: 'Telecom',      color: '#06b6d4' },
    gaming:     { label: 'Gaming',       color: '#10b981' },
    legal:      { label: 'Notary',       color: '#64748b' },
    retail:     { label: 'Commerce',     color: '#ec4899' },
  };"""
    content = content.replace(role_config_old_match.group(0), role_config_new)

# 9. Restore Issuer Portal Header logic (no dropdown)
issuer_header_old_match = re.search(r"<h1 className=\"page-title\" style={{ marginBottom: 4 }}>Enterprise Credentials Portal</h1>.*?</select>\s*</div>", content, re.DOTALL)
if issuer_header_old_match:
    issuer_header_new = """                  <div>
                    <h1 className="page-title" style={{ marginBottom: 4 }}>
                      {role === 'edu' && 'University Credentials Portal'}
                      {role === 'med' && 'Hospital Health Records Portal'}
                      {role === 'finance' && 'Banking KYC & Credit Portal'}
                      {role === 'gov' && 'Government & Identity Portal'}
                      {role === 'hr' && 'Employment & HR Portal'}
                      {role === 'realestate' && 'Real Estate & Housing Portal'}
                      {role === 'travel' && 'Travel & Immigration Portal'}
                      {role === 'insurance' && 'Insurance Providers Portal'}
                      {role === 'web3' && 'Web3 & DeFi Portal'}
                      {role === 'telecom' && 'Telecom & Utilities Portal'}
                      {role === 'gaming' && 'Gaming & Metaverse Portal'}
                      {role === 'legal' && 'Legal & Notary Portal'}
                      {role === 'retail' && 'E-Commerce & Retail Portal'}
                    </h1>
                    <p className="page-subtitle" style={{ marginBottom: 0 }}>Issue cryptographically verifiable credentials directly to user wallets.</p>
                  </div>"""
    content = content.replace(issuer_header_old_match.group(0), issuer_header_new)

# 10. Update HandleIssueCredential references in App.tsx
content = content.replace("onClick={() => handleIssueCredential(enterpriseSector)}", "onClick={() => handleIssueCredential(role!)}")
content = content.replace("role === 'enterprise' && enterpriseSector === '", "role === '")

with open(app_tsx_path, 'w', encoding='utf-8') as f:
    f.write(content)
