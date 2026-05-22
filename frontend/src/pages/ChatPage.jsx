import React, { useState, useEffect, useRef } from 'react';
import { Send, Bot, User, Activity } from 'lucide-react';

// A mock NER highlight component
const NERHighlight = ({ text, entities }) => {
  if (!entities || entities.length === 0) return <span>{text}</span>;
  
  // Sort entities by start index
  const sortedEntities = [...entities].sort((a, b) => a.start - b.start);
  let result = [];
  let lastIndex = 0;

  sortedEntities.forEach((ent, i) => {
    if (ent.start > lastIndex) {
      result.push(<span key={`text-${i}`}>{text.substring(lastIndex, ent.start)}</span>);
    }
    
    // Determine color based on entity label
    let colorClass = "bg-white/20 text-white";
    if (ent.label === "PERSON") colorClass = "bg-blue-500/30 text-blue-200 border border-blue-500/50";
    else if (ent.label === "ORG") colorClass = "bg-green-500/30 text-green-200 border border-green-500/50";
    else if (ent.label === "GPE" || ent.label === "LOC") colorClass = "bg-purple-500/30 text-purple-200 border border-purple-500/50";
    
    result.push(
      <span key={`ent-${i}`} className={`px-1.5 py-0.5 rounded text-xs mx-0.5 font-medium ${colorClass}`} title={ent.label}>
        {text.substring(ent.start, ent.end)}
        <span className="ml-1 opacity-50 text-[10px] uppercase tracking-wider">{ent.label}</span>
      </span>
    );
    lastIndex = ent.end;
  });

  if (lastIndex < text.length) {
    result.push(<span key="text-last">{text.substring(lastIndex)}</span>);
  }

  return <>{result}</>;
};

export default function ChatPage() {
  const [messages, setMessages] = useState([
    { id: 1, role: 'bot', text: 'Hello! I am NeuroBot, an advanced NLP Big Data assistant. How can I help you?', intent: 'greeting', confidence: 1.0, entities: [], sentiment: { label: 'POSITIVE', score: 0.99 } }
  ]);
  const [input, setInput] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const messagesEndRef = useRef(null);
  const ws = useRef(null);
  // Generate a random user id for the session
  const [userId] = useState(() => 'user-' + Math.random().toString(36).substr(2, 9));

  useEffect(() => {
    // Scroll to bottom when messages change
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isTyping]);

  useEffect(() => {
    // Initialize WebSocket
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `ws://localhost:8000/api/chat/ws/${userId}`;
    const wsInstance = new WebSocket(wsUrl);
    ws.current = wsInstance;
    
    let isMounted = true;

    wsInstance.onmessage = (event) => {
      if (!isMounted) return;
      const data = JSON.parse(event.data);
      setIsTyping(false);
      setMessages(prev => {
        const newMessages = [...prev];
        // find last user message and attach entities to it
        for (let i = newMessages.length - 1; i >= 0; i--) {
          if (newMessages[i].role === 'user') {
            newMessages[i].entities = data.entities;
            break;
          }
        }
        return [...newMessages, {
          id: Date.now(),
          role: 'bot',
          text: data.response,
          intent: data.intent,
          confidence: data.confidence,
          sentiment: data.sentiment
        }];
      });
    };

    wsInstance.onerror = (error) => {
      if (!isMounted) return;
      console.error("WebSocket Error:", error);
      setIsTyping(false);
      
      // Fallback message for demo purposes if backend isn't running
      setMessages(prev => {
        // Prevent double error messages in strict mode
        if (prev.length > 0 && prev[prev.length - 1].intent === 'error') return prev;
        
        return [...prev, {
          id: Date.now(),
          role: 'bot',
          text: 'Sorry, I could not connect to the backend server. Is it running on port 8000?',
          intent: 'error',
          confidence: 0,
          entities: [],
          sentiment: { label: 'NEGATIVE', score: 1.0 }
        }];
      });
    };

    return () => {
      isMounted = false;
      if (wsInstance.readyState === WebSocket.OPEN || wsInstance.readyState === WebSocket.CONNECTING) {
        wsInstance.close();
      }
    };
  }, [userId]);

  const handleSend = (e) => {
    e.preventDefault();
    if (!input.trim()) return;

    const userText = input;
    setInput('');
    setMessages(prev => [...prev, { id: Date.now(), role: 'user', text: userText }]);
    setIsTyping(true);

    if (ws.current && ws.current.readyState === WebSocket.OPEN) {
      ws.current.send(userText);
    } else {
      // Fake response if websocket is not connected
      setTimeout(() => {
        setIsTyping(false);
        setMessages(prev => [...prev, {
          id: Date.now() + 1,
          role: 'bot',
          text: 'Simulation Mode: Backend not connected.',
          intent: 'simulation',
          confidence: 0.9,
          entities: [{ text: 'Simulation Mode', label: 'SYSTEM', start: 0, end: 15 }],
          sentiment: { label: 'NEUTRAL', score: 0.5 }
        }]);
      }, 1000);
    }
  };

  return (
    <div className="h-full flex flex-col">
      {/* Header */}
      <div className="px-6 py-4 border-b border-white/10 flex items-center justify-between bg-black/20">
        <div className="flex items-center space-x-3">
          <div className="relative">
            <div className="w-2 h-2 bg-green-500 rounded-full absolute top-0 right-0 animate-pulse"></div>
            <Bot className="w-6 h-6 text-electric" />
          </div>
          <div>
            <h2 className="font-semibold text-lg leading-tight">NeuroBot</h2>
            <p className="text-xs text-white/50">Powered by DistilBERT & Spark</p>
          </div>
        </div>
        <div className="flex items-center space-x-2 text-xs font-medium px-3 py-1.5 rounded-full bg-white/5 border border-white/10">
          <Activity className="w-3.5 h-3.5 text-green-400" />
          <span className="text-white/80">Systems Online</span>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        {messages.map((msg) => (
          <div key={msg.id} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'} animate-slide-up`}>
            <div className={`flex max-w-[80%] ${msg.role === 'user' ? 'flex-row-reverse' : 'flex-row'}`}>
              
              <div className="flex-shrink-0 mx-3">
                <div className={`w-8 h-8 rounded-full flex items-center justify-center ${msg.role === 'user' ? 'bg-violet' : 'bg-electric'}`}>
                  {msg.role === 'user' ? <User className="w-4 h-4 text-white" /> : <Bot className="w-4 h-4 text-white" />}
                </div>
              </div>

              <div className="flex flex-col space-y-1">
                <div className={`px-4 py-3 rounded-2xl shadow-md ${
                  msg.role === 'user' 
                    ? 'bg-gradient-to-br from-violet to-purple-600 text-white rounded-tr-sm' 
                    : 'glass-card text-white rounded-tl-sm'
                }`}>
                  {msg.role === 'user' ? (
                    <p className="text-sm leading-relaxed">
                      <NERHighlight text={msg.text} entities={msg.entities || []} />
                    </p>
                  ) : (
                    <p className="text-sm leading-relaxed">{msg.text}</p>
                  )}
                </div>

                {/* Metadata Badges for Bot */}
                {msg.role === 'bot' && msg.intent && (
                  <div className="flex items-center space-x-2 px-1 mt-1">
                    <span className="text-[10px] font-semibold tracking-wider uppercase px-2 py-0.5 rounded-full bg-white/10 text-white/70 border border-white/5">
                      Intent: <span className="text-electric">{msg.intent}</span> {(msg.confidence * 100).toFixed(1)}%
                    </span>
                    {msg.sentiment && (
                      <span className={`text-[10px] font-semibold tracking-wider uppercase px-2 py-0.5 rounded-full border border-white/5 ${
                        msg.sentiment.label === 'POSITIVE' ? 'bg-green-500/20 text-green-300' :
                        msg.sentiment.label === 'NEGATIVE' ? 'bg-red-500/20 text-red-300' :
                        'bg-gray-500/20 text-gray-300'
                      }`}>
                        {msg.sentiment.label} {(msg.sentiment.score * 100).toFixed(1)}%
                      </span>
                    )}
                  </div>
                )}
              </div>

            </div>
          </div>
        ))}
        
        {isTyping && (
          <div className="flex justify-start animate-fade-in">
            <div className="flex flex-row max-w-[80%]">
              <div className="flex-shrink-0 mx-3">
                <div className="w-8 h-8 rounded-full bg-electric flex items-center justify-center">
                  <Bot className="w-4 h-4 text-white" />
                </div>
              </div>
              <div className="glass-card px-4 py-3 rounded-2xl rounded-tl-sm flex items-center space-x-1">
                <div className="w-2 h-2 bg-white/50 rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></div>
                <div className="w-2 h-2 bg-white/50 rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></div>
                <div className="w-2 h-2 bg-white/50 rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></div>
              </div>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input Area */}
      <div className="p-4 bg-black/20 border-t border-white/5">
        <form onSubmit={handleSend} className="relative flex items-center">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Type your message here..."
            className="w-full bg-white/5 border border-white/10 rounded-xl py-3 pl-4 pr-12 text-sm text-white placeholder-white/40 focus:outline-none focus:ring-2 focus:ring-electric/50 transition-all shadow-inner"
          />
          <button 
            type="submit"
            disabled={!input.trim()}
            className="absolute right-2 p-2 rounded-lg bg-electric/90 text-white hover:bg-electric transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <Send className="w-4 h-4" />
          </button>
        </form>
      </div>
    </div>
  );
}
