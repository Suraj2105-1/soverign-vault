import re

with open('frontend/src/index.css', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Update Root Theme Variables to LIGHT PASTEL theme
old_root = """:root {
  /* Iridescent Glassmorphism Theme */
  --bg-primary:    #0f0c29;
  --bg-secondary:  #302b63;
  --bg-card:       rgba(255, 255, 255, 0.05);

  --accent-lava:   #00f2fe; /* Cyber Cyan */
  --accent-amber:  #ff0844; /* Soft Pink */
  --accent-gold:   #8e2de2; /* Electric Purple */

  --text-primary:  #ffffff;
  --text-secondary:#9ca3af;
  --text-muted:    #4b5563;"""

new_root = """:root {
  /* Light Ethereal Glassmorphism Theme */
  --bg-primary:    #f8fafc;
  --bg-secondary:  #e2e8f0;
  --bg-card:       rgba(255, 255, 255, 0.45);

  --accent-lava:   #6366f1; /* Indigo */
  --accent-amber:  #8b5cf6; /* Violet */
  --accent-gold:   #3b82f6; /* Blue */

  --text-primary:  #0f172a;
  --text-secondary:#334155;
  --text-muted:    #64748b;"""
content = content.replace(old_root, new_root)

# Replace dark text colors in the entire file if they exist as hardcoded values
# The file already uses css variables mostly.

# 2. Update .p-card for Light White Frosted Glass
old_pcard = """.p-card {
  background: var(--bg-card);
  border: 1px solid rgba(255, 255, 255, 0.15);
  border-top: 1px solid rgba(255, 255, 255, 0.25);
  border-left: 1px solid rgba(255, 255, 255, 0.25);
  border-radius: 20px; /* softer edges for glass */
  overflow: hidden;
  position: relative;
  transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
}"""

new_pcard = """.p-card {
  background: var(--bg-card);
  border: 1px solid rgba(255, 255, 255, 0.6);
  border-top: 1px solid rgba(255, 255, 255, 0.9);
  border-left: 1px solid rgba(255, 255, 255, 0.9);
  border-radius: 20px; /* softer edges for glass */
  overflow: hidden;
  position: relative;
  transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1);
  backdrop-filter: blur(24px);
  -webkit-backdrop-filter: blur(24px);
  box-shadow: 0 8px 32px 0 rgba(31, 38, 135, 0.07);
}"""
content = content.replace(old_pcard, new_pcard)

# 3. Update main-content for Frosted Glass
old_main = """.main-content {
  flex: 1;
  padding: 40px;
  max-width: 1400px;
  margin: 40px auto;
  width: calc(100% - 80px);
  position: relative;
  z-index: 10;
  
  /* Glassmorphism Panel */
  background: rgba(255, 255, 255, 0.03);
  backdrop-filter: blur(24px);
  -webkit-backdrop-filter: blur(24px);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-top: 1px solid rgba(255, 255, 255, 0.2);
  border-left: 1px solid rgba(255, 255, 255, 0.2);
  border-radius: 24px;
  box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
}"""

new_main = """.main-content {
  flex: 1;
  padding: 40px;
  max-width: 1400px;
  margin: 40px auto;
  width: calc(100% - 80px);
  position: relative;
  z-index: 10;
  
  /* Glassmorphism Panel */
  background: rgba(255, 255, 255, 0.5);
  backdrop-filter: blur(32px);
  -webkit-backdrop-filter: blur(32px);
  border: 1px solid rgba(255, 255, 255, 0.6);
  border-top: 1px solid rgba(255, 255, 255, 0.9);
  border-left: 1px solid rgba(255, 255, 255, 0.9);
  border-radius: 24px;
  box-shadow: 0 8px 32px 0 rgba(31, 38, 135, 0.07);
}"""
content = content.replace(old_main, new_main)

# 4. Update the animated backgrounds to the bright iridescent pastel palette
old_mesh = """    radial-gradient(ellipse 80% 60% at 20% 10%, rgba(0,242,254,0.15) 0%, transparent 60%),
    radial-gradient(ellipse 60% 50% at 80% 90%, rgba(255,8,68,0.1) 0%, transparent 55%),
    radial-gradient(ellipse 100% 100% at 50% 50%, #24243e 0%, #0f0c29 100%);"""

new_mesh = """    radial-gradient(ellipse 80% 60% at 20% 10%, rgba(192,132,252,0.4) 0%, transparent 60%),
    radial-gradient(ellipse 60% 50% at 80% 90%, rgba(96,165,250,0.4) 0%, transparent 55%),
    radial-gradient(ellipse 100% 100% at 50% 50%, #fdf4ff 0%, #f0fdfa 100%);"""
content = content.replace(old_mesh, new_mesh)

# 5. Fix inputs to be readable in light mode
# currently: background: rgba(0,0,0,0.4);
content = content.replace("background: rgba(0, 0, 0, 0.4);", "background: rgba(255, 255, 255, 0.7);")
content = content.replace("background: rgba(255, 255, 255, 0.05);", "background: rgba(255, 255, 255, 0.7);")
content = content.replace("color: #fff;", "color: var(--text-primary);")
# inputs have color #fff usually
content = re.sub(r'\.form-input \{([^}]*)color:\s*#[fF]{3,6};', r'.form-input {\1color: var(--text-primary);', content)

# 6. Buttons
content = re.sub(r'color:\s*#[fF]{3,6};\s*background:\s*var\(--accent-lava\);', 'color: #ffffff; background: var(--accent-lava);', content)

# Remove the text color override from body if it conflicts
content = content.replace("color: var(--text-primary);", "color: var(--text-primary); font-weight: 500;")

with open('frontend/src/index.css', 'w', encoding='utf-8') as f:
    f.write(content)
