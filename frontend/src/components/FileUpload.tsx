import { useState } from 'react';
import { Upload, CheckCircle, AlertCircle, Loader2 } from 'lucide-react';

export function FileUpload({ onUploaded }: { onUploaded: (docName: string) => void }) {
  const [status, setStatus] = useState<'idle' | 'uploading' | 'success' | 'error'>('idle');
  const [statusText, setStatusText] = useState('');

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setStatus('uploading');
    setStatusText(`Indexing ${file.name}...`);

    const formData = new FormData();
    formData.append('file', file);

    try {
      const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

      
      const res = await fetch(`${API_BASE}/upload`, {
        method: 'POST',
        body: formData,
      });
      const data = await res.json();

      if (!res.ok) throw new Error(data.detail || 'Upload failed');

      setStatus('success');
      setStatusText(`Indexed ${data.chunks_indexed} chunks from ${data.filename}`);
      onUploaded(data.filename);
    } catch (err: any) {
      setStatus('error');
      setStatusText(err.message || 'Failed to upload PDF');
    }
  };

  return (
    <div className="p-4 border border-slate-200 rounded-xl bg-white shadow-sm">
      <label className="flex flex-col items-center justify-center p-4 border-2 border-dashed border-slate-300 rounded-lg cursor-pointer hover:border-blue-500 hover:bg-blue-50/40 transition">
        <Upload className="w-6 h-6 text-blue-600 mb-2" />
        <span className="text-sm font-medium text-slate-700">Upload Financial Policy PDF</span>
        <span className="text-xs text-slate-400 mt-1">PDF files only</span>
        <input type="file" accept=".pdf" onChange={handleFileChange} className="hidden" />
      </label>

      {status !== 'idle' && (
        <div className="mt-3 flex items-center gap-2 text-xs">
          {status === 'uploading' && <Loader2 className="w-4 h-4 animate-spin text-blue-600" />}
          {status === 'success' && <CheckCircle className="w-4 h-4 text-emerald-600" />}
          {status === 'error' && <AlertCircle className="w-4 h-4 text-red-600" />}
          <span className="text-slate-600">{statusText}</span>
        </div>
      )}
    </div>
  );
}
