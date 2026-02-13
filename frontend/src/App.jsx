import { useState } from 'react';
import { Shield, AlertTriangle, CheckCircle, Upload, Link as LinkIcon } from 'lucide-react';

export default function App() {
  const [url, setUrl] = useState('');
  const [file, setFile] = useState(null);
  const [scanning, setScanning] = useState(false);
  const [result, setResult] = useState(null);
  const [count, setCount] = useState(0);

  const handleScan = async () => {
    setScanning(true);
    const formData = new FormData();
    
    if (url) {
      formData.append('url', url);
      const res = await fetch('https://guardrail-backend-5moj.onrender.com/api/scan/url', {
        method: 'POST',
        body: formData
      });
      const data = await res.json();
      setResult(data);
    }
    
    setScanning(false);
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-6xl mx-auto px-4 py-16">
        
        {/* Hero */}
        <div className="text-center mb-12">
          <div className="flex justify-center mb-4">
            <Shield className="h-16 w-16 text-blue-600" />
          </div>
          <h1 className="text-5xl font-bold text-gray-900 mb-4">
            Guardrail
          </h1>
          <p className="text-xl text-gray-600 max-w-3xl mx-auto">
            The first AI Vendor Safety Scanner for Healthcare.
            <span className="block text-blue-600 font-semibold mt-2">
              3 minutes. No signup. Free.
            </span>
          </p>
        </div>

        {/* Scanner Card */}
        <div className="bg-white rounded-2xl shadow-xl p-8 max-w-3xl mx-auto">
          
          <div className="mb-6">
            <input
              type="url"
              placeholder="Paste AI vendor URL (e.g., https://cerner.com)"
              className="w-full p-4 border rounded-lg text-lg"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
            />
          </div>

          <button
            onClick={handleScan}
            disabled={scanning || !url}
            className="w-full bg-blue-600 text-white py-4 rounded-lg text-lg font-semibold hover:bg-blue-700 disabled:bg-gray-300"
          >
            {scanning ? '🔍 Scanning...' : '🚨 Run Safety Scan'}
          </button>

          {/* Results */}
          {result && (
            <div className="mt-8 p-6 border rounded-xl">
              <div className="flex justify-between items-start mb-4">
                <div>
                  <h3 className="text-xl font-bold">{result.vendor_name}</h3>
                  <p className="text-gray-600">{result.summary}</p>
                </div>
                <div className={`text-2xl font-bold ${
                  result.overall_risk === 'CRITICAL' ? 'text-red-600' :
                  result.overall_risk === 'HIGH' ? 'text-orange-600' :
                  result.overall_risk === 'MEDIUM' ? 'text-yellow-600' :
                  'text-green-600'
                }`}>
                  {result.overall_risk} RISK
                </div>
              </div>

              <div className="grid md:grid-cols-2 gap-4">
                {result.red_flags?.map((flag, i) => (
                  <div key={i} className="p-4 bg-red-50 rounded-lg">
                    <AlertTriangle className="h-5 w-5 text-red-600 inline mr-2" />
                    <span className="text-red-700">{flag}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
      {/* Billing Disclaimer */}
      <div className="mt-8 p-4 bg-yellow-50 border border-yellow-200 rounded-lg max-w-3xl mx-auto">
      <p className="text-sm text-yellow-800">
        ⚠️ <strong>Limited scans available:</strong> Due to OpenAI API quota limits, 
        only 5 scans remain today. First come, first served. 
        For guaranteed access or enterprise demos, DM me on LinkedIn.
      </p>
      </div>
    </div>
    
  );
}