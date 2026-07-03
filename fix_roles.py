import re

with open('frontend/src/App.tsx', 'r', encoding='utf-8') as f:
    content = f.read()

# Replace the entire roles array block
old_roles_match = re.search(r"const roles:.*?\];", content, re.DOTALL)
if old_roles_match:
    new_roles = """const roles: { key: Role; title: string; subtitle: string; description: string; tabs: string[]; accent: string; icon: React.ReactNode }[] = [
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
    content = content.replace(old_roles_match.group(0), new_roles)

with open('frontend/src/App.tsx', 'w', encoding='utf-8') as f:
    f.write(content)
