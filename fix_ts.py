import os

path = "frontend/src/App.tsx"

with open(path, "r", encoding="utf-8") as f:
    content = f.read()

# 1. Fix line 602 array roles grouping
content = content.replace("roles.filter(r => r.key === 'edu' || r.key === 'med' || r.key === 'finance')", "roles.filter(r => r.key === 'enterprise')")

# 2. Fix line 895: role === 'edu'
content = content.replace("role === 'edu'", "role === 'enterprise' && enterpriseSector === 'edu'")
content = content.replace("role === 'med'", "role === 'enterprise' && enterpriseSector === 'med'")
content = content.replace("role === 'finance'", "role === 'enterprise' && enterpriseSector === 'finance'")

# 3. Fix line 1419: onClick={() => handleIssueCredential(enterpriseSector)}
content = content.replace("onClick={handleIssueCredential}", "onClick={() => handleIssueCredential(enterpriseSector)}")

# 4. Add missing properties to VC interface and mock data
interface_patch_old = """interface VC {
  id: string;
  issuer: string;
  issuanceDate: string;
  credentialSubject: {
    id: string;
    name: string;
    degree: string;
    gpa: string;
    age: number;
    income: number;
  };
  credentialStatus: {
    id: string;
    type: string;
    statusListIndex: number;
    statusListCredential: string;
  };
  proof: any;
}"""

interface_patch_new = """interface VC {
  id: string;
  issuer: string;
  issuanceDate: string;
  expirationDate?: string;
  credentialSubject: {
    id: string;
    name?: string;
    degree?: string;
    gpa?: string;
    age?: number;
    income?: number;
    portalType?: string;
    attachmentCID?: string;
    [key: string]: any;
  };
  credentialStatus: {
    id: string;
    type: string;
    statusListIndex: number;
    statusListCredential: string;
  };
  proof: any;
}"""

content = content.replace(interface_patch_old, interface_patch_new)

with open(path, "w", encoding="utf-8") as f:
    f.write(content)
