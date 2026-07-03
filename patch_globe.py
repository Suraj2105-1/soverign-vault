import re

with open('frontend/src/App.tsx', 'r', encoding='utf-8') as f:
    content = f.read()

# Add the network globe to the background layers.
old_layers = """      {/* Background layers */}
      <div className="bg-layer bg-mesh" />
      <div className="bg-layer bg-beam" />
      <div className="bg-layer bg-wave" />
      <EnergyCanvas />
      <div className="bg-layer bg-noise" style={{ zIndex: 2 }} />
      <CursorGlow />"""

new_layers = """      {/* Background layers */}
      <div className="bg-layer bg-mesh" />
      
      {/* Global Network Background */}
      <div style={{ position: 'fixed', top: '50%', left: '50%', transform: 'translate(-50%, -50%)', opacity: 0.08, zIndex: 1, pointerEvents: 'none', display: 'flex', justifyContent: 'center', alignItems: 'center', width: '100%', height: '100%', overflow: 'hidden' }}>
         <Globe size={1200} strokeWidth={0.5} color="#00f2fe" style={{ position: 'absolute', animation: 'spin 120s linear infinite' }} />
         <Network size={1400} strokeWidth={0.5} color="#8e2de2" style={{ position: 'absolute', opacity: 0.5, animation: 'spin 180s linear infinite reverse' }} />
      </div>

      <div className="bg-layer bg-beam" />
      <div className="bg-layer bg-wave" />
      <EnergyCanvas />
      <div className="bg-layer bg-noise" style={{ zIndex: 2 }} />
      <CursorGlow />"""

# We also need to add Globe to the lucide-react imports if it's not there.
if "Globe" not in content:
    content = content.replace("from 'lucide-react';", "Globe, \n} from 'lucide-react';")

content = content.replace(old_layers, new_layers)

# We need to make sure the Globe layer is applied to the LandingPage, MainRoleSelect, etc., because they have their own background divs!
# In the new structure, LandingPage, MainRoleSelect, etc., have their own background divs:
old_landing_bg = """      <div className="bg-layer bg-mesh" />
      <div className="bg-layer bg-beam" />
      <div className="bg-layer bg-noise" style={{ zIndex: 2 }} />"""

new_landing_bg = """      <div className="bg-layer bg-mesh" />
      <div style={{ position: 'absolute', top: '50%', left: '50%', transform: 'translate(-50%, -50%)', opacity: 0.12, zIndex: 1, pointerEvents: 'none' }}>
         <Globe size={1000} strokeWidth={0.5} color="#00f2fe" />
      </div>
      <div className="bg-layer bg-beam" />
      <div className="bg-layer bg-noise" style={{ zIndex: 2 }} />"""
content = content.replace(old_landing_bg, new_landing_bg)

old_main_bg = """      <div className="bg-layer bg-mesh" />
      <div className="bg-layer bg-noise" style={{ zIndex: 2 }} />"""

new_main_bg = """      <div className="bg-layer bg-mesh" />
      <div style={{ position: 'absolute', top: '50%', left: '50%', transform: 'translate(-50%, -50%)', opacity: 0.12, zIndex: 1, pointerEvents: 'none' }}>
         <Globe size={1200} strokeWidth={0.5} color="#00f2fe" style={{ animation: 'spin 120s linear infinite' }} />
      </div>
      <div className="bg-layer bg-noise" style={{ zIndex: 2 }} />"""
# Note: we need to replace it carefully since there are multiple occurrences of old_main_bg in IssuerFlow and VerifierFlow too.
content = content.replace(old_main_bg, new_main_bg)

# Add keyframes for spin in index.css
with open('frontend/src/index.css', 'a', encoding='utf-8') as f:
    f.write("\n\n@keyframes spin { 100% { transform: rotate(360deg); } }\n")

with open('frontend/src/App.tsx', 'w', encoding='utf-8') as f:
    f.write(content)
