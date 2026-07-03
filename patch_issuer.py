import os
import re

frontend_path = "frontend/src/App.tsx"
backend_path = "zk/verification_server.py"

def update_app_tsx():
    with open(frontend_path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Replace the issuer header and dropdown
    issuer_header_old = """                <h1 className="page-title">
                  {role === 'edu' && 'University Credentials Portal'}
                  {role === 'med' && 'Hospital Health Records Portal'}
                  {role === 'finance' && 'Bank KYC & Credit Portal'}
                </h1>
                <p className="page-subtitle">
                  {role === 'edu' && 'Issue cryptographically verifiable academic degrees and transcripts directly to student wallets.'}
                  {role === 'med' && 'Issue HIPAA-compliant zero-knowledge health records and vaccination statuses.'}
                  {role === 'finance' && 'Issue secure financial passports for decentralized KYC and income verification.'}
                </p>"""
    
    issuer_header_new = """                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
                  <div>
                    <h1 className="page-title" style={{ marginBottom: 4 }}>Enterprise Credentials Portal</h1>
                    <p className="page-subtitle" style={{ marginBottom: 0 }}>Issue cryptographically verifiable credentials directly to user wallets.</p>
                  </div>
                  <select className="form-input" style={{ width: 250, cursor: 'pointer' }} value={enterpriseSector} onChange={e => setEnterpriseSector(e.target.value)}>
                    <option value="gov">Government & Identity</option>
                    <option value="hr">Employment & HR</option>
                    <option value="realestate">Real Estate & Housing</option>
                    <option value="travel">Travel & Immigration</option>
                    <option value="insurance">Insurance Providers</option>
                    <option value="web3">Web3 & DeFi</option>
                    <option value="telecom">Telecom & Utilities</option>
                    <option value="gaming">Gaming & Metaverse</option>
                    <option value="legal">Legal & Notary</option>
                    <option value="retail">E-Commerce & Retail</option>
                    <option value="edu">University Portal</option>
                    <option value="med">Hospital Health Records</option>
                    <option value="finance">Banking KYC & Credit</option>
                  </select>
                </div>"""

    content = content.replace(issuer_header_old, issuer_header_new)

    # 2. Fix the DB fetch button labels
    db_fetch_old = """                      <button className="btn btn-secondary" style={{ padding: '4px 10px', fontSize: '0.75rem' }} onClick={() => alert('Simulating fetch from internal database...')}>
                        <Activity size={12} style={{ marginRight: 6 }} />
                        {role === 'edu' && 'Fetch from Student DB'}
                        {role === 'med' && 'Fetch from EMR System'}
                        {role === 'finance' && 'Fetch from Core Banking'}
                      </button>"""
                      
    db_fetch_new = """                      <button className="btn btn-secondary" style={{ padding: '4px 10px', fontSize: '0.75rem' }} onClick={() => alert('Simulating fetch from internal database...')}>
                        <Activity size={12} style={{ marginRight: 6 }} />
                        Fetch from Database
                      </button>"""
                      
    content = content.replace(db_fetch_old, db_fetch_new)

    # 3. Fix the "Issue Credential" button to pass enterpriseSector
    issue_button_old = """                          <button className="btn btn-primary" onClick={handleIssueCredential} disabled={activeSigners.length < 3}>
                            <FileSignature size={14} /> Issue VC
                          </button>"""
                          
    issue_button_new = """                          <button className="btn btn-primary" onClick={() => handleIssueCredential(enterpriseSector)} disabled={activeSigners.length < 3}>
                            <FileSignature size={14} /> Issue VC
                          </button>"""

    content = content.replace(issue_button_old, issue_button_new)

    # 4. Modify handleIssueCredential signature
    handle_issue_old = "const handleIssueCredential = async () => {"
    handle_issue_new = "const handleIssueCredential = async (sector: string = 'edu') => {"
    content = content.replace(handle_issue_old, handle_issue_new)

    # 5. Modify body payload for handleIssueCredential to pass sector
    body_payload_old = """      const payload: any = { holderDID, role };"""
    body_payload_new = """      const payload: any = { holderDID, role: sector };"""
    content = content.replace(body_payload_old, body_payload_new)

    # 6. Holder wallet: display the title properly based on sector
    title_logic_old = """                            let title = 'Credential';
                            if (pType === 'edu') title = vc.credentialSubject.degree || 'Academic Degree';
                            if (pType === 'med') title = 'Health Record';
                            if (pType === 'finance') title = 'Financial Passport';"""
                            
    title_logic_new = """                            let title = 'Credential';
                            if (pType === 'edu') title = vc.credentialSubject.degree || 'Academic Degree';
                            if (pType === 'med') title = 'Health Record';
                            if (pType === 'finance') title = 'Financial Passport';
                            if (pType === 'gov') title = 'National Identity Document';
                            if (pType === 'hr') title = 'Employment Record';
                            if (pType === 'realestate') title = 'Property Deed';
                            if (pType === 'travel') title = 'Visa Document';
                            if (pType === 'insurance') title = 'Insurance Policy';
                            if (pType === 'web3') title = 'DeFi Passport';
                            if (pType === 'telecom') title = 'Utility Bill';
                            if (pType === 'gaming') title = 'Gaming Profile';
                            if (pType === 'legal') title = 'Notary Certificate';
                            if (pType === 'retail') title = 'VIP Membership';"""
                            
    content = content.replace(title_logic_old, title_logic_new)

    # 7. Add Verifier Proof Type Options
    verifier_options_old = """                            <option value={0}>Age Range Verification (> 18)</option>
                            <option value={1}>Income Verification (> $60,000)</option>
                            <option value={3}>Credit Score Verification (> 700)</option>"""
                            
    verifier_options_new = """                            <option value={0}>Age Range Verification (> 18)</option>
                            <option value={1}>Income Verification (> $60,000)</option>
                            <option value={3}>Credit Score Verification (> 700)</option>
                            <option value={4}>Security Clearance Active (Gov)</option>
                            <option value={5}>Salary Verification (> $100k) (HR)</option>
                            <option value={6}>Property Value (> $500k) (Real Estate)</option>
                            <option value={7}>Visa Validity (Active) (Travel)</option>
                            <option value={8}>Insurance Coverage (> $1M) (Insurance)</option>
                            <option value={9}>On-chain Credit Score (> 800) (Web3)</option>
                            <option value={10}>Account Good Standing (Telecom)</option>
                            <option value={11}>Gamerscore (> 100k) (Gaming)</option>
                            <option value={12}>Power of Attorney Active (Legal)</option>
                            <option value={13}>Total Spent (> $10k) (Retail)</option>"""
    
    content = content.replace(verifier_options_old, verifier_options_new)

    # 8. Verifier rendering Presentation Request status mapping
    presentation_logic_old = """                                  {networkPresentationRequest.proofType === 0 && `Verifier requests Age Range Proof (Min Age: ${networkPresentationRequest.minAge})`}
                                  {networkPresentationRequest.proofType === 1 && `Verifier requests Income Proof (Min Income: $${networkPresentationRequest.minIncome})`}
                                  {networkPresentationRequest.proofType === 3 && `Verifier requests Credit Score Proof (Min Score: ${networkPresentationRequest.minCreditScore})`}"""
                                  
    presentation_logic_new = """                                  {networkPresentationRequest.proofType === 0 && `Verifier requests Age Range Proof`}
                                  {networkPresentationRequest.proofType === 1 && `Verifier requests Income Proof`}
                                  {networkPresentationRequest.proofType === 3 && `Verifier requests Credit Score Proof`}
                                  {networkPresentationRequest.proofType === 4 && `Verifier requests Security Clearance`}
                                  {networkPresentationRequest.proofType === 5 && `Verifier requests Salary Proof`}
                                  {networkPresentationRequest.proofType === 6 && `Verifier requests Property Value`}
                                  {networkPresentationRequest.proofType === 7 && `Verifier requests Visa Validity`}
                                  {networkPresentationRequest.proofType === 8 && `Verifier requests Insurance Coverage`}
                                  {networkPresentationRequest.proofType === 9 && `Verifier requests Web3 On-chain Credit`}
                                  {networkPresentationRequest.proofType === 10 && `Verifier requests Telecom Standing`}
                                  {networkPresentationRequest.proofType === 11 && `Verifier requests Gamerscore Proof`}
                                  {networkPresentationRequest.proofType === 12 && `Verifier requests Power of Attorney`}
                                  {networkPresentationRequest.proofType === 13 && `Verifier requests Retail Spend`}"""

    content = content.replace(presentation_logic_old, presentation_logic_new)

    with open(frontend_path, "w", encoding="utf-8") as f:
        f.write(content)


def update_verification_server():
    with open(backend_path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Update credential_issue logic with 10 new industries
    issuer_payload_old = """    if data.get("role") == "edu":
        custom_attributes["degree"] = data.get("degree", "B.S. Computer Science")
        custom_attributes["gpa"] = data.get("gpa", "3.8")
    elif data.get("role") == "finance":
        custom_attributes["kycStatus"] = "verified"
    elif data.get("role") == "med":
        custom_attributes["vaccination"] = "Fully Vaccinated"
        custom_attributes["bloodType"] = "O+" """
        
    issuer_payload_new = """    role = data.get("role")
    if role == "edu":
        custom_attributes["degree"] = data.get("degree", "B.S. Computer Science")
        custom_attributes["gpa"] = data.get("gpa", "3.8")
    elif role == "finance":
        custom_attributes["kycStatus"] = "verified"
    elif role == "med":
        custom_attributes["vaccination"] = "Fully Vaccinated"
        custom_attributes["bloodType"] = "O+" 
    elif role == "gov":
        custom_attributes["citizenship"] = "US"
        custom_attributes["securityClearance"] = "Top Secret"
        custom_attributes["clearanceLevel"] = 5
    elif role == "hr":
        custom_attributes["company"] = "Tech Corp"
        custom_attributes["jobTitle"] = "Senior Engineer"
        custom_attributes["annualSalary"] = 120000
    elif role == "realestate":
        custom_attributes["propertyAddress"] = "123 ZK Lane"
        custom_attributes["propertyValue"] = 750000
    elif role == "travel":
        custom_attributes["visaClass"] = "H1B"
        custom_attributes["visaActive"] = True
    elif role == "insurance":
        custom_attributes["provider"] = "SafeGuard"
        custom_attributes["coverageAmount"] = 2000000
    elif role == "web3":
        custom_attributes["walletAgeDays"] = 450
        custom_attributes["onChainCredit"] = 850
    elif role == "telecom":
        custom_attributes["accountStatus"] = "Good Standing"
        custom_attributes["accountStanding"] = 1
    elif role == "gaming":
        custom_attributes["gamerscore"] = 125000
        custom_attributes["banStatus"] = "Clean"
    elif role == "legal":
        custom_attributes["documentType"] = "Power of Attorney"
        custom_attributes["attorneyActive"] = 1
    elif role == "retail":
        custom_attributes["vipTier"] = "Diamond"
        custom_attributes["totalSpent"] = 15000"""

    content = content.replace(issuer_payload_old, issuer_payload_new)

    # 2. Update proof_generate logic with 10 new proof types
    proof_generate_old = """    if proof_type == 0:
        # Age > min_age
        min_age = data.get("minAge", 18)
        if age < min_age:
            return jsonify({"status": "error", "message": f"Age {age} is below minimum {min_age}"}), 400
        public_signals = [min_age, 0] # 0 = not revoked
    elif proof_type == 1:
        # Income > min_income
        min_income = data.get("minIncome", 60000)
        if income < min_income:
            return jsonify({"status": "error", "message": f"Income {income} is below minimum {min_income}"}), 400
        public_signals = [min_income, 0]
    elif proof_type == 2:
        # Vaccination == Fully Vaccinated
        if custom_attributes.get("vaccination") != "Fully Vaccinated":
            return jsonify({"status": "error", "message": "Not fully vaccinated"}), 400
        public_signals = [1, 0]
    elif proof_type == 3:
        # Credit Score > min_score
        min_score = data.get("minCreditScore", 700)
        if credit_score < min_score:
            return jsonify({"status": "error", "message": f"Credit score {credit_score} is below minimum {min_score}"}), 400
        public_signals = [min_score, 0]
    else:
        return jsonify({"status": "error", "message": "Unknown proof type"}), 400"""
        
    proof_generate_new = """    if proof_type == 0:
        min_age = data.get("minAge", 18)
        if age < min_age: return jsonify({"status": "error", "message": f"Age {age} is below minimum {min_age}"}), 400
        public_signals = [min_age, 0]
    elif proof_type == 1:
        min_income = data.get("minIncome", 60000)
        if income < min_income: return jsonify({"status": "error", "message": f"Income {income} is below minimum {min_income}"}), 400
        public_signals = [min_income, 0]
    elif proof_type == 2:
        if custom_attributes.get("vaccination") != "Fully Vaccinated": return jsonify({"status": "error", "message": "Not fully vaccinated"}), 400
        public_signals = [1, 0]
    elif proof_type == 3:
        min_score = data.get("minCreditScore", 700)
        if credit_score < min_score: return jsonify({"status": "error", "message": f"Credit score {credit_score} is below minimum {min_score}"}), 400
        public_signals = [min_score, 0]
    elif proof_type == 4:
        if custom_attributes.get("clearanceLevel", 0) < 5: return jsonify({"status": "error", "message": "No security clearance"}), 400
        public_signals = [5, 0]
    elif proof_type == 5:
        if custom_attributes.get("annualSalary", 0) < 100000: return jsonify({"status": "error", "message": "Salary < 100k"}), 400
        public_signals = [100000, 0]
    elif proof_type == 6:
        if custom_attributes.get("propertyValue", 0) < 500000: return jsonify({"status": "error", "message": "Property < 500k"}), 400
        public_signals = [500000, 0]
    elif proof_type == 7:
        if not custom_attributes.get("visaActive", False): return jsonify({"status": "error", "message": "Visa not active"}), 400
        public_signals = [1, 0]
    elif proof_type == 8:
        if custom_attributes.get("coverageAmount", 0) < 1000000: return jsonify({"status": "error", "message": "Coverage < 1M"}), 400
        public_signals = [1000000, 0]
    elif proof_type == 9:
        if custom_attributes.get("onChainCredit", 0) < 800: return jsonify({"status": "error", "message": "On-chain credit < 800"}), 400
        public_signals = [800, 0]
    elif proof_type == 10:
        if custom_attributes.get("accountStanding", 0) < 1: return jsonify({"status": "error", "message": "Not in good standing"}), 400
        public_signals = [1, 0]
    elif proof_type == 11:
        if custom_attributes.get("gamerscore", 0) < 100000: return jsonify({"status": "error", "message": "Gamerscore < 100k"}), 400
        public_signals = [100000, 0]
    elif proof_type == 12:
        if custom_attributes.get("attorneyActive", 0) < 1: return jsonify({"status": "error", "message": "POA inactive"}), 400
        public_signals = [1, 0]
    elif proof_type == 13:
        if custom_attributes.get("totalSpent", 0) < 10000: return jsonify({"status": "error", "message": "Spend < 10k"}), 400
        public_signals = [10000, 0]
    else:
        return jsonify({"status": "error", "message": "Unknown proof type"}), 400"""

    content = content.replace(proof_generate_old, proof_generate_new)

    with open(backend_path, "w", encoding="utf-8") as f:
        f.write(content)

update_app_tsx()
update_verification_server()
print("Patch applied successfully.")
