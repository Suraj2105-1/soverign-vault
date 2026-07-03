import re

with open('frontend/src/App.tsx', 'r', encoding='utf-8') as f:
    content = f.read()

# Remove enterprise from CREDENTIALS
content = content.replace("enterprise: { username: 'issuer', password: 'sv-issuer-2026' },", "")

# Remove enterprise filter from groups mapping
# If it exists from old code
content = re.sub(r"\{\s*title:\s*\"Credential Issuers\",\s*roles:\s*roles\.filter\(r => r\.key === 'enterprise'\)\s*\},", "", content)

# Remove setEnterpriseSector state
content = re.sub(r"const \[enterpriseSector,\s*setEnterpriseSector\][^;]+;", "", content)

with open('frontend/src/App.tsx', 'w', encoding='utf-8') as f:
    f.write(content)
