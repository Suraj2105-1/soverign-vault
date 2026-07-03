import re

with open('frontend/src/App.tsx', 'r', encoding='utf-8') as f:
    content = f.read()

# Replace handleLogin logic with MetaMask logic
old_login = """const handleLogin = (e: React.FormEvent) => {
    e.preventDefault();
    if (!orgName || !orgId || !subCode) {
      setError('All fields are required.');
      return;
    }
    if (subCode !== 'sv-issuer-2026') {
      setError('Invalid Subscription Code.');
      return;
    }
    if (selectedOrg) onSelect(selectedOrg);
  };"""

new_login = """const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!orgName || !orgId) {
      setError('Organization Name and ID are required.');
      return;
    }
    
    // MetaMask Authentication
    if (!(window as any).ethereum) {
      setError('MetaMask is not installed. Please install it to continue.');
      return;
    }

    try {
      const accounts = await (window as any).ethereum.request({ method: 'eth_requestAccounts' });
      if (accounts.length > 0) {
        console.log("Connected wallet:", accounts[0]);
        // Set the issuer's DID based on their MetaMask wallet address
        // Ideally we'd store this in state, but for now we just proceed
        if (selectedOrg) onSelect(selectedOrg);
      } else {
        setError('No accounts found. Please connect your wallet.');
      }
    } catch (err: any) {
      setError(err.message || 'Failed to connect wallet.');
    }
  };"""

content = content.replace(old_login, new_login)

# Update the form UI to say "Connect MetaMask to Authenticate" instead of "Paid Subscription Auth Code"
old_sub_ui = """            <div style={{ marginBottom: 24 }}>
              <label className="form-label">PAID SUBSCRIPTION AUTH CODE</label>
              <input type="password" value={subCode} onChange={e => setSubCode(e.target.value)} className="form-input" placeholder="Enter auth code (sv-issuer-2026)" />
            </div>

            <button type="submit" className="btn btn-primary" style={{ width: '100%', padding: '16px 0', fontSize: '1rem', fontWeight: 600 }}>
              Authenticate Node
            </button>"""

new_sub_ui = """            <button type="submit" className="btn btn-primary" style={{ width: '100%', padding: '16px 0', fontSize: '1rem', fontWeight: 600, display: 'flex', justifyContent: 'center', alignItems: 'center', gap: '8px' }}>
              <Lock size={18} /> Connect MetaMask to Authenticate
            </button>"""

content = content.replace(old_sub_ui, new_sub_ui)

with open('frontend/src/App.tsx', 'w', encoding='utf-8') as f:
    f.write(content)
