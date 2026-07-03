const fs = require('fs');
let c = fs.readFileSync('src/App.tsx','utf8');
c = c.replace(/const \[([a-zA-Z0-9_]+)\] = useState/g, (m,p1) => `const [${p1}, set${p1.charAt(0).toUpperCase()+p1.slice(1)}] = useState`);

// I also need to restore the missing functions: handleStartDKG, handleProactiveRefresh, handleGenerateZKProof, and the useEffect.
const functionsToInsert = `
  useEffect(() => {
    fetch('/api/status').then(r => r.json()).then(data => {
      if (data.dkgStatus) setDkgStatus(data.dkgStatus);
      if (data.groupAddress) setGroupAddress(data.groupAddress);
      if (data.participants) setParticipants(data.participants);
      if (data.verificationLogs) setVerificationLogs(data.verificationLogs);
    }).catch(() => {});
  }, []);

  const handleStartDKG = async () => {
    setDkgStatus('round1');
    try {
      const res = await fetch('/api/dkg/start', { method: 'POST' });
      const data = await res.json();
      if (data.status === 'success') {
        setGroupAddress(data.groupAddress);
        setParticipants(data.participants);
        setDkgStatus('complete');
      } else { alert("DKG Failed: " + data.message); setDkgStatus('idle'); }
    } catch (e: any) { alert("DKG Failed: " + e.message); setDkgStatus('idle'); }
  };

  const handleProactiveRefresh = async () => {
    if (dkgStatus !== 'complete') return;
    setParticipants(prev => prev.map(p => ({ ...p, status: 'refreshed' })));
    try {
      const res = await fetch('/api/dkg/refresh', { method: 'POST' });
      const data = await res.json();
      if (data.status === 'success') setParticipants(data.participants);
      else { alert("Refresh Failed: " + data.message); setParticipants(prev => prev.map(p => ({ ...p, status: 'verified' }))); }
    } catch (e: any) { alert("Refresh Failed: " + e.message); setParticipants(prev => prev.map(p => ({ ...p, status: 'verified' }))); }
  };

  const handleGenerateZKProof = async (proofType: number) => {
    if (!userVC) return;
    setZkStatus('proving');
    try {
      const threshold = proofType === 1 ? provenMinIncome : (proofType === 3 ? provenMinCreditScore : undefined);
      const res = await fetch('/api/proof/generate', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ proofType, vc: userVC, minAge: provenMinAge, maxAge: provenMaxAge, threshold }) });
      const data = await res.json();
      if (data.status === 'success') {
        const proof = { proofType, solidityProof: data.solidityProof, publicSignals: data.publicSignals,
          holderDID: userVC.credentialSubject.id, credentialHash: data.credentialHash, nonce: data.nonce,
          revocationListId: userVC.credentialStatus.id, revocationIndex: userVC.credentialStatus.statusListIndex };
        setZkProof(proof); setZkStatus('verified');
      } else { setZkStatus('failed'); }
    } catch { setZkStatus('failed'); }
  };
`;

c = c.replace('  const handleCreateDID = async () => {', functionsToInsert + '\n  const handleCreateDID = async () => {');

fs.writeFileSync('src/App.tsx', c);
console.log('App.tsx fixed successfully.');
