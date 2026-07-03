import re

with open('frontend/src/App.tsx', 'r', encoding='utf-8') as f:
    content = f.read()

# Fix 1: The broken roles array duplicate
broken_pattern = r"\]; accent: string; icon: React\.ReactNode \}\[\] = \[\s*\{\s*key: 'admin'.*?\];"
content = re.sub(broken_pattern, "];", content, flags=re.DOTALL)

with open('frontend/src/App.tsx', 'w', encoding='utf-8') as f:
    f.write(content)
