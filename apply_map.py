import re

with open('frontend/src/App.tsx', 'r', encoding='utf-8') as f:
    content = f.read()

# Replace all inline color='#fff' to color='var(--text-primary)'
content = content.replace("color: '#fff'", "color: 'var(--text-primary)'")

# 1. Replace the Globe icons with the SVG World Map Image in App.tsx
old_bg_app = """      {/* Global Network Background */}
      <div style={{ position: 'fixed', top: '50%', left: '50%', transform: 'translate(-50%, -50%)', opacity: 0.08, zIndex: 1, pointerEvents: 'none', display: 'flex', justifyContent: 'center', alignItems: 'center', width: '100%', height: '100%', overflow: 'hidden' }}>
         <Globe size={1200} strokeWidth={0.5} color="#00f2fe" style={{ position: 'absolute', animation: 'spin 120s linear infinite' }} />
         <Network size={1400} strokeWidth={0.5} color="#8e2de2" style={{ position: 'absolute', opacity: 0.5, animation: 'spin 180s linear infinite reverse' }} />
      </div>"""

new_bg_app = """      {/* Global Network Background */}
      <div style={{ position: 'fixed', top: '50%', left: '50%', transform: 'translate(-50%, -50%)', opacity: 0.4, zIndex: 1, pointerEvents: 'none', display: 'flex', justifyContent: 'center', alignItems: 'center', width: '100%', height: '100%', overflow: 'hidden' }}>
         <img src="/world-map.svg" alt="World Map" style={{ width: '110vw', height: '110vh', objectFit: 'cover', filter: 'drop-shadow(0 0 8px rgba(99, 102, 241, 0.4)) opacity(0.5)' }} />
      </div>"""

content = content.replace(old_bg_app, new_bg_app)

# 2. Replace the LandingPage Globe
old_bg_landing = """      <div style={{ position: 'absolute', top: '50%', left: '50%', transform: 'translate(-50%, -50%)', opacity: 0.12, zIndex: 1, pointerEvents: 'none' }}>
         <Globe size={1000} strokeWidth={0.5} color="#00f2fe" />
      </div>"""

new_bg_landing = """      <div style={{ position: 'absolute', top: '50%', left: '50%', transform: 'translate(-50%, -50%)', opacity: 0.4, zIndex: 1, pointerEvents: 'none', width: '100%', height: '100%' }}>
         <img src="/world-map.svg" alt="World Map" style={{ width: '100%', height: '100%', objectFit: 'cover', filter: 'drop-shadow(0 0 8px rgba(99, 102, 241, 0.4)) opacity(0.5)' }} />
      </div>"""
content = content.replace(old_bg_landing, new_bg_landing)

# 3. Replace the MainRoleSelect Globe
old_bg_main = """      <div style={{ position: 'absolute', top: '50%', left: '50%', transform: 'translate(-50%, -50%)', opacity: 0.12, zIndex: 1, pointerEvents: 'none' }}>
         <Globe size={1200} strokeWidth={0.5} color="#00f2fe" style={{ animation: 'spin 120s linear infinite' }} />
      </div>"""

new_bg_main = """      <div style={{ position: 'absolute', top: '50%', left: '50%', transform: 'translate(-50%, -50%)', opacity: 0.4, zIndex: 1, pointerEvents: 'none', width: '100%', height: '100%' }}>
         <img src="/world-map.svg" alt="World Map" style={{ width: '100%', height: '100%', objectFit: 'cover', filter: 'drop-shadow(0 0 8px rgba(99, 102, 241, 0.4)) opacity(0.5)' }} />
      </div>"""
content = content.replace(old_bg_main, new_bg_main)

# Also ensure form labels are dark text, not var(--text-muted) which is a bit light for forms.
content = content.replace("color: 'var(--text-muted)'", "color: 'var(--text-primary)'")

with open('frontend/src/App.tsx', 'w', encoding='utf-8') as f:
    f.write(content)
