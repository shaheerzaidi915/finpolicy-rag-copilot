import { useState } from 'react';
import { Send, ShieldAlert, FileText } from 'lucide-react';
import type { Message } from '../hooks/useStreamChat';

interface ChatBoxProps {
  messages: Message[];
  isStreaming: boolean;
  onSend: (query: string) => void;
  onSelectCitation: (docName: string, page: number) => void;
}

export function ChatBox({ messages, isStreaming, onSend, onSelectCitation }: ChatBoxProps) {
  const [input, setInput] = useState('');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) return;
    onSend(input);
    setInput('');
  };

  // Highlights [DocName, Page X] as interactive citation buttons
  const renderWithCitations = (text: string) => {
    const parts = text.split(/(\[[^\]]+,\s*Page\s*\d+\])/g);
    return parts.map((part, idx) => {
      const match = part.match(/^\[([^\]]+),\s*Page\s*(\d+)\]$/);
      if (match) {
        const [, docName, pageStr] = match;
        return (
          <button
            key={idx}
            type="button"
            onClick={() => onSelectCitation(docName.trim(), Number(pageStr))}
            className="inline-flex items-center gap-1 mx-1 px-2 py-0.5 text-xs font-medium bg-blue-100 text-blue-800 rounded-md hover:bg-blue-200 transition cursor-pointer"
          >
            <FileText className="w-3 h-3" />
            {docName.trim()}, p.{pageStr}
          </button>
        );
      }
      return <span key={idx}>{part}</span>;
    });
  };

  return (
    <div className="flex flex-col h-full bg-white border border-slate-200 rounded-xl shadow-sm overflow-hidden">
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.length === 0 && (
          <div className="text-center text-slate-400 text-sm mt-20">
            Upload a financial policy PDF on the left, then ask a compliance question below.
          </div>
        )}

        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`flex flex-col ${msg.role === 'user' ? 'items-end' : 'items-start'}`}
          >
            <div
              className={`max-w-[85%] rounded-xl px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap ${
                msg.role === 'user'
                  ? 'bg-blue-600 text-white'
                  : 'bg-slate-100 text-slate-800'
              }`}
            >
              {msg.role === 'assistant' ? renderWithCitations(msg.content) : msg.content}
            </div>

            {msg.redactedFields && msg.redactedFields.length > 0 && (
              <div className="mt-1.5 flex items-center gap-1.5 text-xs text-amber-700 bg-amber-50 border border-amber-200 px-2.5 py-1 rounded-md">
                <ShieldAlert className="w-3.5 h-3.5" />
                <span>
                  Compliance Guardrail: Masked {msg.redactedFields.join(', ')} before LLM inference
                </span>
              </div>
            )}
          </div>
        ))}
      </div>

      <form onSubmit={handleSubmit} className="p-3 border-t border-slate-200 flex gap-2 bg-slate-50">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about fees, limits, or policy terms..."
          disabled={isStreaming}
          className="flex-1 px-3.5 py-2 text-sm bg-white border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
        <button
          type="submit"
          disabled={isStreaming || !input.trim()}
          className="px-4 py-2 bg-blue-600 text-white text-sm font-medium rounded-lg hover:bg-blue-700 disabled:opacity-50 flex items-center gap-1.5 cursor-pointer"
        >
          <Send className="w-4 h-4" />
          Send
        </button>
      </form>
    </div>
  );
}
