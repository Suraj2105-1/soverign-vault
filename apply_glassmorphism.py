import re

with open('frontend/src/index.css', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Update Root Theme Variables
old_root = """:root {
  --bg-primary:    #050507;
  --bg-secondary:  #0c0c11;
  --bg-card:       rgba(18, 18, 25, 0.75);

  --accent-lava:   #ff6a00;
  --accent-amber:  #ffb300;
  --accent-gold:   #ffd54f;"""

new_root = """:root {
  /* Iridescent Glassmorphism Theme */
  --bg-primary:    #0f0c29;
  --bg-secondary:  #302b63;
  --bg-card:       rgba(255, 255, 255, 0.05);

  --accent-lava:   #00f2fe; /* Cyber Cyan */
  --accent-amber:  #ff0844; /* Soft Pink */
  --accent-gold:   #8e2de2; /* Electric Purple */"""

content = content.replace(old_root, new_root)

# 2. Update .p-card for Frosted Glass
old_pcard = """.p-card {
  background: var(--bg-card);
  border: 1px solid var(--border-subtle);
  border-radius: 12px;
  overflow: hidden;
  position: relative;
  transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1);
}"""

new_pcard = """.p-card {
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
content = content.replace(old_pcard, new_pcard)

# 3. Update main-content for Frosted Glass
old_main = """.main-content {
  flex: 1;
  padding: 40px;
  max-width: 1400px;
  margin: 0 auto;
  width: 100%;
  position: relative;
  z-index: 10;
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
  background: rgba(255, 255, 255, 0.03);
  backdrop-filter: blur(24px);
  -webkit-backdrop-filter: blur(24px);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-top: 1px solid rgba(255, 255, 255, 0.2);
  border-left: 1px solid rgba(255, 255, 255, 0.2);
  border-radius: 24px;
  box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
}"""
content = content.replace(old_main, new_main)

# 4. Update the animated backgrounds to the iridescent pastel palette
old_mesh = """    radial-gradient(ellipse 80% 60% at 20% 10%, rgba(255,106,0,0.06) 0%, transparent 60%),
    radial-gradient(ellipse 60% 50% at 80% 90%, rgba(255,179,0,0.04) 0%, transparent 55%),
    radial-gradient(ellipse 100% 100% at 50% 50%, #0c0c11 0%, #050507 100%);"""

new_mesh = """    radial-gradient(ellipse 80% 60% at 20% 10%, rgba(0,242,254,0.15) 0%, transparent 60%),
    radial-gradient(ellipse 60% 50% at 80% 90%, rgba(255,8,68,0.1) 0%, transparent 55%),
    radial-gradient(ellipse 100% 100% at 50% 50%, #24243e 0%, #0f0c29 100%);"""
content = content.replace(old_mesh, new_mesh)

with open('frontend/src/index.css', 'w', encoding='utf-8') as f:
    f.write(content)
