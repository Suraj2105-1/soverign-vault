import re

with open('frontend/src/App.tsx', 'r', encoding='utf-8') as f:
    content = f.read()

# Modify MainRoleSelect definition to accept dkgStatus
old_main_def = "function MainRoleSelect({ onSelect }: { onSelect: (r: 'issuer' | 'holder' | 'verifier') => void }) {"
new_main_def = "function MainRoleSelect({ onSelect, dkgStatus }: { onSelect: (r: 'issuer' | 'holder' | 'verifier') => void, dkgStatus: string }) {"
content = content.replace(old_main_def, new_main_def)

# Add the network status badge inside MainRoleSelect
old_header = '<h2 style={{ textAlign: \'center\', fontSize: \'2rem\', color: \'#fff\', marginBottom: 40, letterSpacing: -0.5 }}>Select Network Participation Mode</h2>'
new_header = """<div style={{ display: 'flex', justifyContent: 'center', marginBottom: 20 }}>
          <div style={{ background: dkgStatus === 'complete' ? 'rgba(16, 185, 129, 0.1)' : 'rgba(239, 68, 68, 0.1)', border: `1px solid ${dkgStatus === 'complete' ? '#10b981' : '#ef4444'}`, padding: '6px 16px', borderRadius: 20, color: dkgStatus === 'complete' ? '#10b981' : '#ef4444', fontSize: '0.85rem', fontWeight: 600, display: 'flex', alignItems: 'center', gap: 8 }}>
            <div style={{ width: 8, height: 8, borderRadius: '50%', background: dkgStatus === 'complete' ? '#10b981' : '#ef4444', boxShadow: `0 0 8px ${dkgStatus === 'complete' ? '#10b981' : '#ef4444'}` }} />
            DKG Network: {dkgStatus === 'complete' ? 'ACTIVE' : 'OFFLINE (Requires Infrastructure Activation)'}
          </div>
        </div>
        <h2 style={{ textAlign: 'center', fontSize: '2rem', color: '#fff', marginBottom: 40, letterSpacing: -0.5 }}>Select Network Participation Mode</h2>"""
content = content.replace(old_header, new_header)

# In App(), pass dkgStatus to MainRoleSelect
old_render = "if (appStage === 'role-selection') return <MainRoleSelect onSelect={(r) => {"
new_render = "if (appStage === 'role-selection') return <MainRoleSelect dkgStatus={dkgStatus} onSelect={(r) => {"
content = content.replace(old_render, new_render)

# Now, to make the warning even stronger, if dkg is not complete, we should add a small red warning in the verifier and holder cards if we wanted, but the global badge is enough.
# Let's also enforce it in the Verifier and Holder flows, or just visually. The visual badge is what they meant.

with open('frontend/src/App.tsx', 'w', encoding='utf-8') as f:
    f.write(content)
