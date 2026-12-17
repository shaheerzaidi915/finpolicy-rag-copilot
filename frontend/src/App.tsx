import { useState } from 'react';
import { ShieldCheck, FileText } from 'lucide-react';
import { FileUpload } from './components/FileUpload';
import { ChatBox } from './components/ChatBox';
import { useStreamChat } from './hooks/useStreamChat';

export default function App() {
  const { messages, isStreaming, sendMessage } = useStreamChat();
  const [docs, setDocs] = useState<string[]>([]);
  const [activeCitation, setActiveCitation] = useState<{ docName: string; page: number } | null>(
    null
  );

  return (
    <div className="min-h-screen bg-slate-100 text-slate-900 flex flex-col">
      <header className="bg-white border-b border-slate-200 px-6 py-3.5 flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <ShieldCheck className="w-6 h-6 text-blue-600" />
          <h1 className="font-semibold text-lg">FinPolicy RAG Copilot</h1>
        </div>
        <span className="text-xs text-slate-500 bg-slate-100 px-2.5 py-1 rounded-full">
          Hybrid pgvector Search + PII Guardrails
        </span>
      </header>

      <main className="flex-1 max-w-6xl w-full mx-auto p-6 grid grid-cols-1 md:grid-cols-3 gap-6 h-[calc(100vh-64px)]">
        {/* Left Sidebar: Document Upload & Citation Inspector */}
        <div className="space-y-4 flex flex-col">
          <FileUpload
            onUploaded={(docName) => setDocs((prev) => Array.from(new Set([...prev, docName])))}
          />

          <div className="p-4 bg-white border border-slate-200 rounded-xl shadow-sm">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">
              Indexed Documents
            </h2>
            {docs.length === 0 ? (
              <p className="text-xs text-slate-400">No documents uploaded in this session.</p>
            ) : (
              <ul className="space-y-1.5">
                {docs.map((d) => (
                  <li key={d} className="flex items-center gap-2 text-xs text-slate-700">
                    <FileText className="w-3.5 h-3.5 text-blue-600" />
                    <span className="truncate">{d}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>

          {activeCitation && (
            <div className="p-4 bg-blue-50 border border-blue-200 rounded-xl">
              <h3 className="text-xs font-semibold text-blue-900">Selected Citation</h3>
              <p className="text-sm font-medium text-blue-800 mt-1">{activeCitation.docName}</p>
              <p className="text-xs text-blue-700 mt-0.5">Referenced Page: {activeCitation.page}</p>
            </div>
          )}
        </div>

        {/* Right Panel: Streaming Chat */}
        <div className="md:col-span-2 h-full">
          <ChatBox
            messages={messages}
            isStreaming={isStreaming}
            onSend={sendMessage}
            onSelectCitation={(docName, page) => setActiveCitation({ docName, page })}
          />
        </div>
      </main>
    </div>
  );
}
