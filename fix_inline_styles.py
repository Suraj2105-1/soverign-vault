import re

with open('frontend/src/App.tsx', 'r', encoding='utf-8') as f:
    content = f.read()

# Replace hardcoded white text colors
content = re.sub(r"color:\s*'#fff'", "color: 'var(--text-primary)'", content)
content = re.sub(r'color:\s*"#fff"', "color: 'var(--text-primary)'", content)
content = re.sub(r"color:\s*'#ffffff'", "color: 'var(--text-primary)'", content)
content = re.sub(r'color:\s*"#ffffff"', "color: 'var(--text-primary)'", content)

# Replace hardcoded dark card backgrounds
content = content.replace("background: 'rgba(15,23,42,0.6)'", "background: 'var(--bg-card)'")
content = content.replace("background: 'rgba(5,5,7,0.8)'", "background: 'var(--bg-card)'")
content = content.replace("background: 'rgba(255,255,255,0.02)'", "background: 'var(--bg-card)'")
content = content.replace("background: 'rgba(255,255,255,0.03)'", "background: 'var(--bg-card)'")
content = content.replace("background: 'rgba(255,255,255,0.05)'", "background: 'var(--bg-card)'")

# Replace hardcoded dark mesh backgrounds in LandingPage etc if any remain.
# Actually, the user screenshotted LandingPage with dark grey cards (`rgba(15,23,42,0.6)`). That's now `var(--bg-card)`.

# Let's fix the App.tsx background variable, which has `<div data-theme={role} style={{ minHeight: '100vh', background: 'var(--bg-primary)' }}>`
# The background map in `App.tsx` has `opacity: 0.4` but the cards don't have backdrop-filter blur unless we give them `className="p-card"`.
# In my `rewrite_app.py`, for the LandingPage pricing cards, I wrote: `className="p-card" style={{ flex: 1, padding: 30, border: '1px solid rgba(255,255,255,0.1)', background: 'rgba(15,23,42,0.6)' }}`.
# I should remove the inline background and border styles so it falls back to the CSS class!
content = re.sub(r"className=\"p-card\"\s+style=\{\{\s*(.*?)\s*border:\s*'1px solid rgba\(255,255,255,0.1\)',\s*background:\s*'var\(--bg-card\)'\s*\}\}", r'className="p-card" style={{ \1 }}', content)
content = re.sub(r"className=\"p-card\"\s+style=\{\{\s*(.*?)\s*background:\s*'var\(--bg-card\)'\s*\}\}", r'className="p-card" style={{ \1 }}', content)
# Just to be safe, replace the specific landing page hardcodes:
content = content.replace("border: '1px solid rgba(255,255,255,0.1)', background: 'var(--bg-card)'", "")
content = content.replace("background: 'transparent', border: '1px solid #10b981'", "background: 'transparent', border: '1px solid var(--accent-gold)', color: 'var(--text-primary)'")

# The ISSUER/HOLDER/VERIFIER cards have inline styles:
# className="p-card" style={{ flex: 1, padding: 40, cursor: 'pointer', textAlign: 'center', transition: 'all 0.3s', border: '1px solid rgba(14, 165, 233, 0.3)' }}
# This overrides the nice borders in CSS. Let's remove the inline borders from p-card if they exist.
content = re.sub(r"className=\"p-card\"\s+style=\{\{(.*?),\s*border:\s*'1px solid rgba\([^)]+\)'\s*\}\}", r'className="p-card" style={{\1}}', content)

# The form inputs currently have a class "form-input" which is styled in index.css.
# Let's verify `form-input` styling in index.css. I already updated `apply_light_glassmorphism.py` to change `form-input` background to light, but the screenshot shows they are very bright white which contrasts nicely. But text inside is dark. That's fine.
# Wait, "Organization Name" label is hardcoded?
# `<label className="form-label">Organization Name...`
# form-label in index.css has `color: var(--text-secondary);`.

# In the VerifierFlow, cards have inline borders:
# `border: \`1px solid ${v.color}40\``
# `onMouseEnter={(e) => { e.currentTarget.style.transform = 'translateY(-3px)'; e.currentTarget.style.borderColor = v.color; }}`
# Let's keep those but maybe make sure background is transparent or var(--bg-card).

with open('frontend/src/App.tsx', 'w', encoding='utf-8') as f:
    f.write(content)
