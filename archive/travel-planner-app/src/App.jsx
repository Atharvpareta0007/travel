import { useState, useEffect, useRef, useCallback } from "react";

const API_BASE = "";  // Vite proxy forwards to V15 backend (localhost:8000)

const C = {
  bg: '#04080f', card: '#0b1627', cardHover: '#0e1d33',
  gold: '#c8a84b', goldLight: '#e6c96e', goldGlow: 'rgba(200,168,75,0.18)',
  goldBorder: 'rgba(200,168,75,0.22)', text: '#ede3cc', textMuted: '#8095ab',
  textDim: '#3d5060', green: '#3fcf8e', red: '#ff6b6b', blue: '#4a9eff',
  border: 'rgba(255,255,255,0.05)', borderGold: 'rgba(200,168,75,0.2)',
};

const CAT_META = {
  sightseeing: { icon: '🏛️', color: '#4a9eff', label: 'Sightseeing' },
  food: { icon: '🍽️', color: '#ff8c42', label: 'Dining' },
  transport: { icon: '🚌', color: '#9b8fff', label: 'Transport' },
  accommodation: { icon: '🏨', color: '#3fcf8e', label: 'Stay' },
  entertainment: { icon: '🎭', color: '#ff6b8a', label: 'Entertainment' },
  nature: { icon: '🌿', color: '#5fce7f', label: 'Nature' },
  shopping: { icon: '🛍️', color: '#ffbe3b', label: 'Shopping' },
  default: { icon: '📍', color: '#c8a84b', label: 'Activity' },
};

const QUESTIONS = [
  { id: 'destination', text: "✈️ Where's your dream destination?", type: 'text', placeholder: 'Paris, Tokyo, Goa, Rajasthan...' },
  { id: 'duration', text: "📅 How many days is your trip?", type: 'number', min: 1, max: 30, placeholder: '7' },
  { id: 'dates', text: "🗓️ When are you planning to travel?", type: 'text', placeholder: 'e.g. March 2026, Dec 20–27...' },
  { id: 'travelers', text: "👥 Who's joining you?", type: 'quick', options: ['Solo', 'Couple', 'Family with kids', 'Friend group'] },
  { id: 'budget', text: "💰 What's your budget style?", type: 'quick', options: ['Budget 🎒', 'Comfort ✨', 'Luxury 👑'] },
  { id: 'pace', text: "🌊 How do you like to travel?", type: 'quick', options: ['Slow & relaxed', 'Balanced', 'Pack it all in!'] },
  {
    id: 'interests', text: "🎯 What excites you? (pick all that apply)", type: 'multi',
    options: ['🏛️ Culture & Art', '🍜 Food & Dining', '🌿 Nature & Outdoors', '📜 History', '🛍️ Shopping', '🌙 Nightlife', '🧗 Adventure', '🤝 Local Life']
  },
];

function useStyles() {
  useEffect(() => {
    if (document.getElementById('tp-s')) return;
    const s = document.createElement('style');
    s.id = 'tp-s';
    s.textContent = `
      @import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@400;600;700&family=DM+Sans:wght@400;500;600&family=DM+Mono&display=swap');
      .tp * { box-sizing:border-box; margin:0; padding:0; }
      .tp ::-webkit-scrollbar { width:4px; }
      .tp ::-webkit-scrollbar-thumb { background:rgba(200,168,75,.22); border-radius:2px; }
      .tp .ns { scrollbar-width:none; }
      .tp .ns::-webkit-scrollbar { display:none; }
      @keyframes tpUp   { from{opacity:0;transform:translateY(12px)} to{opacity:1;transform:none} }
      @keyframes tpIn   { from{opacity:0} to{opacity:1} }
      @keyframes tpSpin { to{transform:rotate(360deg)} }
      @keyframes tpPulse{ 0%,100%{opacity:1;transform:scale(1)} 50%{opacity:.6;transform:scale(1.1)} }
      @keyframes tpShake{ 0%,100%{transform:translateX(0)} 25%{transform:translateX(-4px)} 75%{transform:translateX(4px)} }
      .tp .msg { animation: tpUp .32s ease both; }
      .tp .act { transition: all .2s; }
      .tp .act:hover { background:#0e1d33!important; transform:translateX(3px); }
      .tp .chip { transition: all .18s; cursor:pointer; }
      .tp .chip:hover { border-color:#c8a84b!important; color:#c8a84b!important; }
      .tp .day-edit-btn { transition: all .2s; opacity:0; }
      .tp .day-card:hover .day-edit-btn { opacity:1; }
    `;
    document.head.appendChild(s);
  }, []);
}

export default function App() {
  useStyles();

  const [phase, setPhase] = useState('chat');
  const [messages, setMessages] = useState([]);
  const [qIndex, setQIndex] = useState(0);
  const [answers, setAnswers] = useState({});
  const [inputVal, setInputVal] = useState('');
  const [selected, setSelected] = useState([]);
  const [isTyping, setIsTyping] = useState(false);
  const [itinerary, setItinerary] = useState(null);
  const [activeDay, setActiveDay] = useState(0);
  const [error, setError] = useState('');
  const [progress, setProgress] = useState(0);
  const [stageLabel, setStageLabel] = useState('');

  // ── Per-day editing state ──
  const [editingDay, setEditingDay] = useState(null);
  const [refinePrompt, setRefinePrompt] = useState('');
  const [regenerating, setRegenerating] = useState(false);

  const chatEnd = useRef(null);
  const inputRef = useRef(null);

  const addBot = useCallback((text, extra = {}) =>
    setMessages(m => [...m, { role: 'bot', text, ...extra, id: Date.now() + Math.random() }]), []);
  const addUser = useCallback((text) =>
    setMessages(m => [...m, { role: 'user', text, id: Date.now() + Math.random() }]), []);

  const askQ = useCallback((idx) => {
    if (idx >= QUESTIONS.length) return;
    setIsTyping(true);
    setTimeout(() => {
      setIsTyping(false);
      const q = QUESTIONS[idx];
      setQIndex(idx); setSelected([]);
      addBot(q.text, { qType: q.type, options: q.options, min: q.min, max: q.max });
    }, 550);
  }, [addBot]);

  const initRef = useRef(false);
  useEffect(() => {
    if (initRef.current) return;
    initRef.current = true;
    setTimeout(() => {
      addBot("👋 Welcome! I'm your Travel Planner Pro concierge powered by the V15 engine. Let's craft a perfect itinerary — optimized for production speed and quality.");
      setTimeout(() => askQ(0), 800);
    }, 300);
  }, []);

  useEffect(() => { chatEnd.current?.scrollIntoView({ behavior: 'smooth' }); }, [messages, isTyping]);
  useEffect(() => { if (!isTyping) setTimeout(() => inputRef.current?.focus(), 80); }, [qIndex, isTyping]);

  const submitAnswer = useCallback((val, displayVal) => {
    const q = QUESTIONS[qIndex];
    const updated = { ...answers, [q.id]: val };
    setAnswers(updated);
    addUser(displayVal || val);
    if (qIndex + 1 < QUESTIONS.length) askQ(qIndex + 1);
    else generate(updated);
  }, [qIndex, answers, addUser, askQ]);

  /* ══════════ INITIAL GENERATION — calls V14 BACKEND ══════════ */
  const generate = async (a) => {
    setPhase('generating');
    setProgress(5); setError('');
    setStageLabel('Connecting to V14 AI engine…');

    const STAGES = [
      'Connecting to V14 backend…',
      'Fetching destination data…',
      'Running semantic search…',
      'Ranking POIs with AI…',
      'Optimizing routes…',
      'Adding LLM enhancements…',
      'Finalizing V14 itinerary…',
    ];
    let si = 0;
    const prog = setInterval(() => {
      setProgress(p => {
        const next = Math.min(p + Math.random() * 5, 88);
        const idx = Math.min(Math.floor(next / 15), STAGES.length - 1);
        if (idx !== si) { si = idx; setStageLabel(STAGES[idx]); }
        return next;
      });
    }, 600);

    try {
      // Parse duration from "X days" string
      const numDays = parseInt(a.duration) || 3;

      // Map traveler types to V14 format
      const travelerTypeMap = {
        'Solo': 'solo',
        'Couple': 'couple',
        'Family with kids': 'family',
        'Friend group': 'backpacker'
      };

      // Map interests to V14 format - matching valid interests in V14 backend
      const interestMap = {
        '🏛️ Culture & Art': 'culture',
        '🍜 Food & Dining': 'food',
        '🌿 Nature & Outdoors': 'nature',
        '📜 History': 'heritage',
        '🛍️ Shopping': 'shopping',
        '🌙 Nightlife': 'activities',  // Fixed: 'nightlife' -> 'activities'
        '🧗 Adventure': 'adventure',
        '🤝 Local Life': 'culture'
      };

      const interests = a.interests ? a.interests.split(',').map(s => {
        const trimmed = s.trim();
        return interestMap[trimmed] || trimmed.toLowerCase();
      }) : ['culture', 'heritage'];

      const res = await fetch(`${API_BASE}/generate-itinerary`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          destination: a.destination,
          days: numDays,
          traveler_type: travelerTypeMap[a.travelers] || 'solo',
          interests: interests,
        }),
      });

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        const errorMessage = errData?.detail || errData?.error || errData?.message || `V14 Server error ${res.status}`;
        console.error('V14 API Error:', errData);
        throw new Error(errorMessage);
      }

      const itin = await res.json();
      console.log('V14 Response:', itin);

      // V14 backend now returns all fields the frontend needs directly
      const transformedItinerary = {
        ...itin,
        // Ensure days array exists (V14 returns 'days' directly)
        days: itin.days || [],
        // _backend_ms comes directly from V14 pipeline
        _backend_ms: itin._backend_ms || 0,
      };

      clearInterval(prog);
      setProgress(100); setStageLabel('✅ V14 Done!');
      setTimeout(() => { setItinerary(transformedItinerary); setActiveDay(0); setPhase('itinerary'); }, 500);

    } catch (err) {
      clearInterval(prog);
      setError(`V14 Generation failed: ${err.message}`);
      setPhase('chat');
    }
  };

  /* ══════════ REGENERATE SINGLE DAY — calls LOCAL BACKEND ══════════ */
  const regenerateDay = async (dayIndex) => {
    setRegenerating(true);
    setEditingDay(null);

    const day = itinerary.days[dayIndex];

    try {
      const res = await fetch(`${API_BASE}/regenerate-day`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          itinerary_id: itinerary.itinerary_id,
          day_number: day.day,
          modification_prompt: refinePrompt,
          interests: answers.interests ? answers.interests.split(',').map(s => s.trim()) : [],
        }),
      });

      if (!res.ok) {
        throw new Error('Regeneration failed');
      }

      const newDay = await res.json();

      setItinerary(prev => ({
        ...prev,
        days: prev.days.map((d, i) => i === dayIndex ? newDay : d),
      }));

      setRefinePrompt('');
      setRegenerating(false);

    } catch (err) {
      setError(`Day regeneration failed: ${err.message}`);
      setRegenerating(false);
    }
  };

  const restart = () => {
    setPhase('chat'); setMessages([]); setAnswers({});
    setItinerary(null); setQIndex(0); setError('');
    setEditingDay(null); setRefinePrompt('');
    setTimeout(() => {
      addBot("👋 Let's plan another trip! Where to next?");
      setTimeout(() => askQ(0), 700);
    }, 150);
  };

  return (
    <div className="tp" style={{ fontFamily: "'DM Sans',sans-serif", background: C.bg, minHeight: '100vh', color: C.text, position: 'relative', overflow: 'hidden' }}>
      {/* Orbs */}
      <div style={{ position: 'fixed', top: '8%', left: '4%', width: 380, height: 380, background: 'radial-gradient(circle,rgba(200,168,75,.07) 0%,transparent 70%)', borderRadius: '50%', animation: 'tpOrb 9s ease-in-out infinite', pointerEvents: 'none', zIndex: 0 }} />
      <div style={{ position: 'fixed', bottom: '8%', right: '4%', width: 460, height: 460, background: 'radial-gradient(circle,rgba(59,141,255,.05) 0%,transparent 70%)', borderRadius: '50%', animation: 'tpOrb 11s ease-in-out infinite reverse', pointerEvents: 'none', zIndex: 0 }} />

      {phase === 'chat' && <ChatUI messages={messages} isTyping={isTyping} qIndex={qIndex} answers={answers} inputVal={inputVal} setInputVal={setInputVal} inputRef={inputRef} selected={selected} setSelected={setSelected} submitAnswer={submitAnswer} chatEnd={chatEnd} error={error} />}
      {phase === 'generating' && <Generating progress={progress} stage={stageLabel} destination={answers.destination} />}
      {phase === 'itinerary' && itinerary && (
        <Itinerary
          itinerary={itinerary}
          activeDay={activeDay}
          setActiveDay={setActiveDay}
          onRestart={restart}
          editingDay={editingDay}
          setEditingDay={setEditingDay}
          refinePrompt={refinePrompt}
          setRefinePrompt={setRefinePrompt}
          regenerateDay={regenerateDay}
          regenerating={regenerating}
        />
      )}
    </div>
  );
}

/* ══════════════════ CHAT ══════════════════ */
function ChatUI({ messages, isTyping, qIndex, answers, inputVal, setInputVal, inputRef, selected, setSelected, submitAnswer, chatEnd, error }) {
  const q = QUESTIONS[qIndex];
  const answered = Object.keys(answers).length;

  const handleText = () => {
    if (!inputVal.trim()) return;
    submitAnswer(inputVal.trim());
    setInputVal('');
  };

  const handleNumber = () => {
    const num = parseInt(inputVal);
    if (!num || num < 1 || num > 30) return;
    submitAnswer(`${num} days`);
    setInputVal('');
  };

  const handleMulti = () => {
    if (!selected.length) return;
    submitAnswer(selected.join(', '), selected.join(' · '));
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', minHeight: '100vh', maxWidth: 740, margin: '0 auto', padding: '0 16px', position: 'relative', zIndex: 1 }}>
      {/* Header */}
      <div style={{ padding: '22px 0 14px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: `1px solid ${C.border}` }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <div style={{ width: 38, height: 38, borderRadius: 10, background: `linear-gradient(135deg,${C.gold},#8b6b2a)`, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 18 }}>✈️</div>
          <div>
            <div style={{ fontFamily: "'Cormorant Garamond',serif", fontSize: 21, fontWeight: 700, color: C.text, letterSpacing: .4 }}>Travel Planner Pro</div>
            <div style={{ fontSize: 11, color: C.textMuted, letterSpacing: .5, textTransform: 'uppercase' }}>V15 Production Engine · 4-Signal Ranking · Sub-2s Latency</div>
          </div>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <span style={{ fontSize: 12, color: C.textMuted }}>{answered}/{QUESTIONS.length}</span>
          <div style={{ width: 80, height: 4, background: C.card, borderRadius: 2, overflow: 'hidden' }}>
            <div style={{ height: '100%', width: `${(answered / QUESTIONS.length) * 100}%`, background: `linear-gradient(90deg,${C.gold},${C.goldLight})`, borderRadius: 2, transition: 'width .5s' }} />
          </div>
        </div>
      </div>

      {/* Messages */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '18px 0 8px', display: 'flex', flexDirection: 'column', gap: 12 }}>
        {messages.map(m => (
          <div key={m.id} className="msg" style={{ display: 'flex', justifyContent: m.role === 'user' ? 'flex-end' : 'flex-start', alignItems: 'flex-end', gap: 10 }}>
            {m.role === 'bot' && <div style={{ width: 32, height: 32, borderRadius: '50%', background: `linear-gradient(135deg,${C.gold},#6b4f1a)`, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 13, flexShrink: 0 }}>✈</div>}
            <div style={{ maxWidth: '78%', padding: m.role === 'bot' ? '13px 17px' : '11px 17px', borderRadius: m.role === 'bot' ? '4px 17px 17px 17px' : '17px 4px 17px 17px', background: m.role === 'bot' ? C.card : `linear-gradient(135deg,${C.gold}20,${C.goldLight}15)`, border: `1px solid ${m.role === 'bot' ? C.border : C.goldBorder}`, color: m.role === 'bot' ? C.text : C.goldLight, fontSize: 14, lineHeight: 1.6 }}>
              {m.text}
            </div>
          </div>
        ))}

        {isTyping && (
          <div className="msg" style={{ display: 'flex', alignItems: 'flex-end', gap: 10 }}>
            <div style={{ width: 32, height: 32, borderRadius: '50%', background: `linear-gradient(135deg,${C.gold},#6b4f1a)`, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 13 }}>✈</div>
            <div style={{ padding: '13px 18px', borderRadius: '4px 17px 17px 17px', background: C.card, border: `1px solid ${C.border}`, display: 'flex', gap: 5 }}>
              {[0, 1, 2].map(i => <div key={i} style={{ width: 7, height: 7, borderRadius: '50%', background: C.gold, animation: `tpPulse 1.1s ${i * .2}s ease-in-out infinite` }} />)}
            </div>
          </div>
        )}

        {error && (
          <div style={{ background: 'rgba(255,107,107,.1)', border: `1px solid rgba(255,107,107,.25)`, borderRadius: 10, padding: '12px 16px' }}>
            <div style={{ color: C.red, fontSize: 14, fontWeight: 600 }}>⚠️ {error}</div>
          </div>
        )}

        <div ref={chatEnd} />
      </div>

      {/* Input */}
      {!isTyping && q && (
        <div className="msg" style={{ padding: '14px 0 22px' }}>
          {q.type === 'text' && (
            <div style={{ display: 'flex', gap: 10, background: C.card, border: `1px solid ${C.borderGold}`, borderRadius: 13, padding: '11px 13px', alignItems: 'center' }}>
              <input ref={inputRef} value={inputVal} onChange={e => setInputVal(e.target.value)} onKeyDown={e => e.key === 'Enter' && !e.shiftKey && handleText()} placeholder={q.placeholder}
                style={{ flex: 1, background: 'transparent', border: 'none', color: C.text, fontSize: 14, outline: 'none' }} />
              <button onClick={handleText} disabled={!inputVal.trim()} style={{ width: 36, height: 36, borderRadius: 9, background: inputVal.trim() ? C.gold : C.card, border: `1px solid ${inputVal.trim() ? C.gold : C.border}`, color: inputVal.trim() ? '#050505' : C.textDim, fontSize: 16, display: 'flex', alignItems: 'center', justifyContent: 'center', transition: 'all .18s', cursor: inputVal.trim() ? 'pointer' : 'not-allowed' }}>→</button>
            </div>
          )}

          {q.type === 'number' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              <div style={{ display: 'flex', gap: 10, background: C.card, border: `1px solid ${C.borderGold}`, borderRadius: 13, padding: '11px 13px', alignItems: 'center' }}>
                <input ref={inputRef} type="number" min={q.min} max={q.max} value={inputVal} onChange={e => setInputVal(e.target.value)} onKeyDown={e => e.key === 'Enter' && handleNumber()} placeholder={q.placeholder}
                  style={{ flex: 1, background: 'transparent', border: 'none', color: C.text, fontSize: 14, outline: 'none' }} />
                <button onClick={handleNumber} disabled={!inputVal.trim()} style={{ width: 36, height: 36, borderRadius: 9, background: inputVal.trim() ? C.gold : C.card, border: `1px solid ${inputVal.trim() ? C.gold : C.border}`, color: inputVal.trim() ? '#050505' : C.textDim, fontSize: 16, display: 'flex', alignItems: 'center', justifyContent: 'center', transition: 'all .18s', cursor: inputVal.trim() ? 'pointer' : 'not-allowed' }}>→</button>
              </div>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                {[3, 5, 7, 10, 14].map(n => (
                  <button key={n} className="chip" onClick={() => submitAnswer(`${n} days`)}
                    style={{ padding: '7px 16px', borderRadius: 50, border: `1px solid ${C.border}`, background: C.card, color: C.text, fontSize: 13 }}>{n} days</button>
                ))}
              </div>
            </div>
          )}

          {q.type === 'quick' && (
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 9 }}>
              {q.options.map(o => (
                <button key={o} className="chip" onClick={() => submitAnswer(o)}
                  style={{ padding: '9px 20px', borderRadius: 50, border: `1px solid ${C.border}`, background: C.card, color: C.text, fontSize: 14 }}>{o}</button>
              ))}
            </div>
          )}

          {q.type === 'multi' && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 11 }}>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 9 }}>
                {q.options.map(o => {
                  const on = selected.includes(o);
                  return (
                    <button key={o} className="chip" onClick={() => setSelected(s => on ? s.filter(x => x !== o) : [...s, o])}
                      style={{ padding: '9px 17px', borderRadius: 50, border: `1px solid ${on ? C.gold : C.border}`, background: on ? C.goldGlow : C.card, color: on ? C.goldLight : C.text, fontSize: 14, transition: 'all .18s' }}>{o}</button>
                  );
                })}
              </div>
              {selected.length > 0 && (
                <button onClick={handleMulti} style={{ padding: '11px 26px', borderRadius: 9, background: C.gold, border: 'none', color: '#050505', fontSize: 14, fontWeight: 600, alignSelf: 'flex-start' }}>
                  Continue with {selected.length} selected →
                </button>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

/* ══════════════════ GENERATING ══════════════════ */
function Generating({ progress, stage, destination }) {
  const pct = Math.round(progress);
  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 36, padding: 40, position: 'relative', zIndex: 1 }}>
      <div style={{ textAlign: 'center' }}>
        <h1 style={{ fontFamily: "'Cormorant Garamond',serif", fontSize: 'clamp(30px,5vw,50px)', fontWeight: 700, color: C.text, marginBottom: 8, lineHeight: 1.2 }}>Crafting Your Journey</h1>
        <p style={{ fontSize: 16, color: C.textMuted }}>Building your itinerary for <span style={{ color: C.gold, fontWeight: 500 }}>{destination}</span></p>
      </div>
      <div style={{ position: 'relative', width: 110, height: 110 }}>
        <svg viewBox="0 0 110 110" style={{ width: '100%', height: '100%' }}>
          <circle cx="55" cy="55" r="46" fill="none" stroke={C.border} strokeWidth="5" />
          <circle cx="55" cy="55" r="46" fill="none" stroke={C.gold} strokeWidth="5" strokeLinecap="round"
            strokeDasharray={`${2 * Math.PI * 46}`} strokeDashoffset={`${2 * Math.PI * 46 * (1 - pct / 100)}`}
            transform="rotate(-90 55 55)" style={{ transition: 'stroke-dashoffset .45s ease' }} />
        </svg>
        <div style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <span style={{ fontFamily: "'DM Mono',monospace", fontSize: 18, fontWeight: 600, color: C.gold }}>{pct}%</span>
        </div>
      </div>
      <p key={stage} style={{ fontSize: 14, color: C.textMuted, textAlign: 'center', animation: 'tpIn .35s ease', minHeight: 20 }}>{stage}</p>
    </div>
  );
}

/* ══════════════════ ITINERARY ══════════════════ */
function Itinerary({ itinerary, activeDay, setActiveDay, onRestart, editingDay, setEditingDay, refinePrompt, setRefinePrompt, regenerateDay, regenerating }) {
  const day = itinerary.days[activeDay];
  const maxD = itinerary.days.length;

  return (
    <div style={{ minHeight: '100vh', position: 'relative', zIndex: 1 }}>
      {/* Hero */}
      <div style={{ background: 'linear-gradient(180deg,rgba(200,168,75,.08) 0%,transparent 100%)', borderBottom: `1px solid ${C.borderGold}`, padding: '30px 24px 26px' }}>
        <div style={{ maxWidth: 980, margin: '0 auto' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: 14 }}>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 9, marginBottom: 10 }}>
                <div style={{ width: 34, height: 34, borderRadius: 8, background: `linear-gradient(135deg,${C.gold},#6b4f1a)`, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 15 }}>✈️</div>
                <span style={{ fontSize: 11, color: C.textMuted, letterSpacing: 1, textTransform: 'uppercase', fontWeight: 500 }}>Travel Planner Pro · V15 Production Excellence · Optimized Performance</span>
              </div>
              <h1 style={{ fontFamily: "'Cormorant Garamond',serif", fontSize: 'clamp(26px,5vw,44px)', fontWeight: 700, color: C.text, lineHeight: 1.15, marginBottom: 8 }}>{itinerary.title}</h1>
              <p style={{ fontSize: 15, color: C.textMuted, maxWidth: 520, lineHeight: 1.65 }}>{itinerary.tagline}</p>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, marginTop: 12 }}>
                {itinerary.bestFor?.map(t => <span key={t} style={{ padding: '3px 12px', borderRadius: 50, background: C.goldGlow, border: `1px solid ${C.goldBorder}`, color: C.gold, fontSize: 11, fontWeight: 500 }}>{t}</span>)}
              </div>
              {itinerary._backend_ms && (
                <div style={{ marginTop: 8, fontSize: 11, color: C.textDim }}>
                  ⚡ Generated by V14 in {(itinerary._backend_ms / 1000).toFixed(1)}s · {itinerary.cache_hit ? '⚡ Cached' : '🔄 Fresh'} · {itinerary.llm_enhanced ? '🧠 AI Enhanced' : '📋 Standard'}
                </div>
              )}
            </div>
            <button onClick={onRestart}
              style={{ padding: '9px 18px', borderRadius: 9, background: 'transparent', border: `1px solid ${C.border}`, color: C.textMuted, fontSize: 13, cursor: 'pointer', transition: 'all .2s' }}
              onMouseOver={e => { e.currentTarget.style.borderColor = C.gold; e.currentTarget.style.color = C.gold }}
              onMouseOut={e => { e.currentTarget.style.borderColor = C.border; e.currentTarget.style.color = C.textMuted }}>
              ← Plan New Trip
            </button>
          </div>
        </div>
      </div>

      <div style={{ maxWidth: 980, margin: '0 auto', padding: '24px 24px 60px', display: 'flex', flexDirection: 'column', gap: 20 }}>
        {/* Overview */}
        <div style={{ padding: '18px 22px', background: C.card, borderRadius: 13, border: `1px solid ${C.border}` }}>
          <div style={{ fontSize: 11, color: C.textMuted, textTransform: 'uppercase', letterSpacing: 1, marginBottom: 7 }}>Trip Overview</div>
          <p style={{ fontSize: 14, color: C.text, lineHeight: 1.75 }}>{itinerary.overview}</p>
        </div>

        {/* Tips */}
        {itinerary.tips?.length > 0 && (
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill,minmax(210px,1fr))', gap: 10 }}>
            {itinerary.tips.map((t, i) => (
              <div key={i} style={{ padding: '13px 15px', background: C.card, borderRadius: 11, border: `1px solid ${C.border}`, display: 'flex', gap: 10, alignItems: 'flex-start', transition: 'border-color .2s' }}
                onMouseOver={e => e.currentTarget.style.borderColor = C.goldBorder}
                onMouseOut={e => e.currentTarget.style.borderColor = C.border}>
                <span style={{ fontSize: 18 }}>{t.icon}</span>
                <p style={{ fontSize: 12, color: C.textMuted, lineHeight: 1.55 }}>{t.tip}</p>
              </div>
            ))}
          </div>
        )}

        {/* Day tabs */}
        <div className="ns" style={{ display: 'flex', gap: 9, overflowX: 'auto', paddingBottom: 2 }}>
          {itinerary.days.map((d, i) => (
            <button key={i} onClick={() => setActiveDay(i)}
              style={{ padding: '9px 19px', borderRadius: 50, border: `1px solid ${i === activeDay ? C.gold : C.border}`, background: i === activeDay ? C.goldGlow : C.card, color: i === activeDay ? C.goldLight : C.textMuted, fontSize: 12, fontWeight: i === activeDay ? 600 : 400, cursor: 'pointer', whiteSpace: 'nowrap', flexShrink: 0, transition: 'all .18s' }}>
              Day {d.day} · {d.title}
            </button>
          ))}
        </div>

        {/* ══════════ DAY CARD with EDITING ══════════ */}
        <div key={activeDay} className="day-card" style={{ position: 'relative', animation: 'tpUp .32s ease both' }}>

          {/* Day header with edit button */}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 18, gap: 12 }}>
            <div>
              <h2 style={{ fontFamily: "'Cormorant Garamond',serif", fontSize: 30, fontWeight: 700, color: C.text }}>{day.title}</h2>
              <p style={{ color: C.textMuted, fontSize: 14, marginTop: 4, fontStyle: 'italic' }}>{day.theme}</p>
            </div>

            {/* ── EDIT BUTTON ── */}
            <button
              className="day-edit-btn"
              onClick={() => setEditingDay(editingDay === activeDay ? null : activeDay)}
              disabled={regenerating}
              style={{ padding: '8px 16px', borderRadius: 8, border: `1px solid ${editingDay === activeDay ? C.gold : C.border}`, background: editingDay === activeDay ? C.goldGlow : 'transparent', color: editingDay === activeDay ? C.gold : C.textMuted, fontSize: 13, fontWeight: 500, cursor: regenerating ? 'not-allowed' : 'pointer', transition: 'all .2s', display: 'flex', alignItems: 'center', gap: 6 }}>
              ✏️ {editingDay === activeDay ? 'Cancel' : 'Customize'}
            </button>
          </div>

          {/* ── EDIT PROMPT INPUT ── */}
          {editingDay === activeDay && !regenerating && (
            <div className="msg" style={{ marginBottom: 18, padding: '16px', background: C.cardHover, borderRadius: 12, border: `1px solid ${C.goldBorder}` }}>
              <div style={{ fontSize: 12, color: C.gold, fontWeight: 600, marginBottom: 8 }}>💬 What would you like to change about Day {day.day}?</div>
              <div style={{ display: 'flex', gap: 10 }}>
                <input
                  value={refinePrompt}
                  onChange={e => setRefinePrompt(e.target.value)}
                  onKeyDown={e => e.key === 'Enter' && refinePrompt.trim() && regenerateDay(activeDay)}
                  placeholder="e.g. Make it more foodie-focused, replace museum with a park..."
                  style={{ flex: 1, padding: '10px 14px', background: C.card, border: `1px solid ${C.border}`, borderRadius: 9, color: C.text, fontSize: 14, outline: 'none' }} />
                <button
                  onClick={() => regenerateDay(activeDay)}
                  disabled={!refinePrompt.trim()}
                  style={{ padding: '10px 20px', borderRadius: 9, background: refinePrompt.trim() ? C.gold : C.card, border: `1px solid ${refinePrompt.trim() ? C.gold : C.border}`, color: refinePrompt.trim() ? '#050505' : C.textDim, fontSize: 14, fontWeight: 600, cursor: refinePrompt.trim() ? 'pointer' : 'not-allowed', transition: 'all .18s' }}>
                  ✨ Regenerate
                </button>
              </div>
            </div>
          )}

          {/* ── REGENERATING STATE ── */}
          {regenerating && editingDay === null && (
            <div className="msg" style={{ marginBottom: 18, padding: '16px', background: C.cardHover, borderRadius: 12, border: `1px solid ${C.blue}44`, display: 'flex', alignItems: 'center', gap: 12 }}>
              <div style={{ width: 20, height: 20, border: `3px solid ${C.blue}44`, borderTopColor: C.blue, borderRadius: '50%', animation: 'tpSpin 1s linear infinite' }} />
              <span style={{ fontSize: 14, color: C.blue }}>Regenerating Day {activeDay + 1} with fresh data from your engine...</span>
            </div>
          )}

          {/* Activities */}
          <div style={{ display: 'flex', flexDirection: 'column' }}>
            {day.activities.map((act, i) => {
              const meta = CAT_META[act.category] || CAT_META.default;
              const isLast = i === day.activities.length - 1;
              return (
                <div key={i} style={{ display: 'flex' }}>
                  <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', width: 52, flexShrink: 0 }}>
                    {i > 0 && <div style={{ width: 2, height: 10, background: `${meta.color}44` }} />}
                    <div style={{ width: 11, height: 11, borderRadius: '50%', background: meta.color, border: `2px solid ${C.bg}`, flexShrink: 0, zIndex: 1 }} />
                    {!isLast && <div style={{ width: 2, flex: 1, background: `${meta.color}33`, minHeight: 24 }} />}
                  </div>
                  <div className="act" style={{ flex: 1, padding: '14px 18px', background: C.card, borderRadius: 13, border: `1px solid ${C.border}`, marginBottom: 8, marginLeft: 5 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: 8 }}>
                      <div style={{ display: 'flex', gap: 9, alignItems: 'flex-start' }}>
                        <span style={{ fontSize: 17, marginTop: 1 }}>{meta.icon}</span>
                        <div>
                          <div style={{ fontSize: 15, fontWeight: 600, color: C.text }}>{act.name}</div>
                          <div style={{ display: 'flex', gap: 8, marginTop: 3, flexWrap: 'wrap', alignItems: 'center' }}>
                            <span style={{ fontFamily: "'DM Mono',monospace", fontSize: 11, color: C.gold, fontWeight: 600 }}>{act.time}</span>
                            <span style={{ fontSize: 11, color: C.textDim }}>·</span>
                            <span style={{ fontSize: 12, color: C.textMuted }}>{act.duration}</span>
                            <span style={{ fontSize: 11, color: C.textDim }}>·</span>
                            <span style={{ padding: '1px 7px', borderRadius: 4, fontSize: 10, fontWeight: 600, color: meta.color, background: `${meta.color}18`, textTransform: 'uppercase', letterSpacing: .3 }}>{meta.label}</span>
                          </div>
                        </div>
                      </div>
                      <div style={{ textAlign: 'right', flexShrink: 0 }}>
                        <div style={{ fontSize: 11, color: C.textDim, marginTop: 2 }}>📍 {act.location}</div>
                      </div>
                    </div>
                    <p style={{ fontSize: 13, color: C.textMuted, lineHeight: 1.65, marginTop: 9 }}>{act.description}</p>
                    {act.tip && (
                      <div style={{ marginTop: 9, padding: '7px 11px', background: C.goldGlow, borderRadius: 7, border: `1px solid ${C.goldBorder}`, display: 'flex', gap: 7 }}>
                        <span style={{ fontSize: 12 }}>💡</span>
                        <p style={{ fontSize: 12, color: C.gold, lineHeight: 1.5 }}>{act.tip}</p>
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Day nav */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 6 }}>
          <button onClick={() => setActiveDay(d => Math.max(0, d - 1))} disabled={activeDay === 0}
            style={{ padding: '9px 22px', borderRadius: 9, border: `1px solid ${C.border}`, background: 'transparent', color: activeDay === 0 ? C.textDim : C.textMuted, fontSize: 13, opacity: activeDay === 0 ? .4 : 1, cursor: activeDay === 0 ? 'not-allowed' : 'pointer' }}>← Previous</button>
          <span style={{ fontFamily: "'DM Mono',monospace", fontSize: 12, color: C.textDim }}>{activeDay + 1} / {maxD}</span>
          <button onClick={() => setActiveDay(d => Math.min(maxD - 1, d + 1))} disabled={activeDay === maxD - 1}
            style={{ padding: '9px 22px', borderRadius: 9, border: `1px solid ${activeDay === maxD - 1 ? C.border : C.borderGold}`, background: activeDay === maxD - 1 ? 'transparent' : C.goldGlow, color: activeDay === maxD - 1 ? C.textDim : C.goldLight, fontSize: 13, opacity: activeDay === maxD - 1 ? .4 : 1, cursor: activeDay === maxD - 1 ? 'not-allowed' : 'pointer' }}>Next →</button>
        </div>
      </div>
    </div>
  );
}
