import { useEffect, useRef, useState } from 'react';
import { Bot, FileText, MessageSquare, Plus, Send, UploadCloud, Trash2, Sparkles, PanelLeftClose, CircleHelp, Settings2, LoaderCircle, CheckCircle2 } from 'lucide-react';

type Doc = { id: string; filename: string; chunks: number; created_at?: string };
type Source = { filename: string; page: number; score: number };
type Message = { role: 'user' | 'assistant'; content: string; sources?: Source[] };
const API = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/$/, '');

export default function App() {
  const [token, setToken] = useState(() => localStorage.getItem('rag_token') || '');
  const [docs, setDocs] = useState<Doc[]>([]);
  const [messages, setMessages] = useState<Message[]>([{ role: 'assistant', content: 'Hey! I’m your document intelligence assistant. Upload a PDF to your knowledge base, then ask me anything about it.' }]);
  const [question, setQuestion] = useState('');
  const [busy, setBusy] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [notice, setNotice] = useState('');
  const fileRef = useRef<HTMLInputElement>(null);
  const endRef = useRef<HTMLDivElement>(null);

  async function request(path: string, init: RequestInit = {}) {
    const headers = new Headers(init.headers || {});
    if (token) headers.set('Authorization', `Bearer ${token}`);
    const response = await fetch(`${API}${path}`, { ...init, headers });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.detail || `Request failed (${response.status})`);
    return data;
  }
  async function startSession() {
    const data = await request('/api/session', { method: 'POST' });
    localStorage.setItem('rag_token', data.access_token); setToken(data.access_token);
  }
  async function loadDocs() { if (!token) return; try { const data = await request('/api/documents'); setDocs(data.documents); } catch (e) { setNotice((e as Error).message); } }
  useEffect(() => { if (!token) void startSession().catch(e => setNotice(e.message)); }, []);
  useEffect(() => { void loadDocs(); }, [token]);
  useEffect(() => { endRef.current?.scrollIntoView({ behavior: 'smooth' }); }, [messages]);

  async function upload(file?: File) {
    if (!file) return;
    if (file.type !== 'application/pdf' && !file.name.toLowerCase().endsWith('.pdf')) { setNotice('Please choose a PDF file.'); return; }
    setUploading(true); setNotice('');
    try { const body = new FormData(); body.append('file', file); const data = await request('/api/documents', { method: 'POST', body }); setDocs(old => [data, ...old]); setNotice(`${file.name} is ready to use.`); }
    catch (e) { setNotice((e as Error).message); } finally { setUploading(false); if (fileRef.current) fileRef.current.value = ''; }
  }
  async function removeDoc(id: string) { try { await request(`/api/documents/${id}`, { method: 'DELETE' }); setDocs(old => old.filter(d => d.id !== id)); } catch (e) { setNotice((e as Error).message); } }
  async function send() {
    const text = question.trim(); if (!text || busy) return;
    setMessages(old => [...old, { role: 'user', content: text }]); setQuestion(''); setBusy(true); setNotice('');
    try { const data = await request('/api/chat', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ question: text }) }); setMessages(old => [...old, { role: 'assistant', content: data.answer, sources: data.sources }]); }
    catch (e) { setMessages(old => [...old, { role: 'assistant', content: `I couldn’t complete that request: ${(e as Error).message}` }]); }
    finally { setBusy(false); }
  }

  return <div className="app-shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-mark"><Sparkles size={19}/></div><div><strong>RAG<span> Intelligence</span></strong><small>YOUR KNOWLEDGE, CONNECTED</small></div><button className="icon-btn mobile-hide"><PanelLeftClose size={17}/></button></div>
      <button className="new-chat" onClick={() => setMessages([{ role: 'assistant', content: 'New conversation started. What would you like to explore in your documents?' }])}><Plus size={17}/> New conversation</button>
      <div className="nav-label">WORKSPACE</div><div className="nav-item active"><MessageSquare size={17}/> AI assistant</div><div className="nav-item"><FileText size={17}/> Knowledge base <span className="count">{docs.length}</span></div>
      <div className="side-section"><div className="section-heading"><span>YOUR DOCUMENTS</span><button className="tiny-btn" onClick={() => fileRef.current?.click()}><Plus size={15}/></button></div>
        {docs.length === 0 ? <div className="empty-docs">Your library is empty.<br/>Upload a PDF to begin.</div> : docs.map(doc => <div className="doc-row" key={doc.id}><FileText size={15}/><span title={doc.filename}>{doc.filename}</span><button className="delete-btn" title="Remove document" onClick={() => void removeDoc(doc.id)}><Trash2 size={14}/></button></div>)}
      </div>
      <div className="sidebar-bottom"><div className="model-status"><span className="status-dot"/><div><b>Gemma 3 · 4B</b><small>MODEL CONFIGURED</small></div></div><div className="nav-item muted"><Settings2 size={16}/> Settings</div><div className="nav-item muted"><CircleHelp size={16}/> Help & feedback</div></div>
    </aside>
    <main className="main-panel">
      <header className="topbar"><div><span className="eyebrow">WORKSPACE / AI ASSISTANT</span><h1>Document assistant</h1></div><div className="top-actions"><span className="secure-pill"><span className="status-dot"/> Private workspace</span><div className="avatar">R</div></div></header>
      <section className="chat-area"><div className="conversation">
        <div className="welcome-line"><div className="assistant-icon"><Bot size={21}/></div><div><b>RAG Intelligence</b><span>Grounded answers from your documents</span></div><span className="online-pill">● ONLINE</span></div>
        {messages.map((m, i) => <div className={`message ${m.role}`} key={i}><div className="message-avatar">{m.role === 'assistant' ? <Sparkles size={16}/> : 'You'}</div><div className="message-body"><div className="message-name">{m.role === 'assistant' ? 'Assistant' : 'You'}</div><p>{m.content}</p>{m.sources && m.sources.length > 0 && <div className="sources"><div className="sources-title">SOURCES USED</div>{m.sources.map((s, j) => <div className="source-chip" key={j}><FileText size={13}/><span>{s.filename}</span><b>p. {s.page}</b></div>)}</div>}</div></div>)}
        {busy && <div className="message assistant"><div className="message-avatar"><Sparkles size={16}/></div><div className="message-body"><div className="message-name">Assistant</div><div className="thinking"><LoaderCircle size={15}/> Searching your knowledge base and generating an answer…</div></div></div>}
        <div ref={endRef}/>
      </div></section>
      <div className="composer-wrap">{notice && <div className="notice"><CheckCircle2 size={14}/>{notice}</div>}<div className="composer"><textarea value={question} onChange={e => setQuestion(e.target.value)} onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); void send(); } }} placeholder="Ask a question about your documents…" rows={1}/><button className="send-btn" disabled={!question.trim() || busy || !token} onClick={() => void send()}><Send size={17}/></button></div><div className="composer-foot"><span>AI can make mistakes. Verify important information with the source.</span><span>ENTER TO SEND · SHIFT + ENTER FOR NEW LINE</span></div></div>
    </main>
    <aside className="right-panel"><div className="right-head"><div><span className="eyebrow">YOUR KNOWLEDGE</span><h2>Knowledge base</h2></div><button className="icon-btn"><Settings2 size={17}/></button></div><div className="upload-card"><div className="upload-icon"><UploadCloud size={22}/></div><h3>Add documents</h3><p>Upload PDF files to build your private knowledge base.</p><button onClick={() => fileRef.current?.click()} disabled={uploading}>{uploading ? <><LoaderCircle size={15} className="spin"/> Indexing…</> : <><Plus size={16}/> Upload PDF</>}</button><small>PDF · UP TO 10 MB PER FILE</small></div><input ref={fileRef} type="file" accept="application/pdf,.pdf" hidden onChange={e => void upload(e.target.files?.[0])}/>
      <div className="right-section"><div className="section-heading"><span>LIBRARY OVERVIEW</span><span className="live-label">LIVE</span></div><div className="stat-card"><div className="stat-icon"><FileText size={17}/></div><div><strong>{docs.length}</strong><span>Indexed documents</span></div></div><div className="stat-card"><div className="stat-icon"><Sparkles size={17}/></div><div><strong>{docs.reduce((n, d) => n + d.chunks, 0)}</strong><span>Knowledge chunks</span></div></div></div>
      <div className="privacy-note"><div className="privacy-icon">✦</div><div><b>Your workspace is isolated</b><p>Documents uploaded here are only searchable within this browser workspace.</p></div></div>
    </aside>
  </div>;
}
