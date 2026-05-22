import React, { useState } from 'react';
import ChatPage from './pages/ChatPage';
import DashboardPage from './pages/DashboardPage';
import { MessageSquare, BarChart2 } from 'lucide-react';

function App() {
  const [activeTab, setActiveTab] = useState('chat');

  return (
    <div className="min-h-screen flex flex-col bg-navy-900 text-white font-sans relative overflow-hidden">
      {/* Abstract Background Elements */}
      <div className="absolute top-[-10%] left-[-10%] w-96 h-96 bg-electric/20 rounded-full blur-[120px] pointer-events-none"></div>
      <div className="absolute bottom-[-10%] right-[-10%] w-96 h-96 bg-violet/20 rounded-full blur-[120px] pointer-events-none"></div>

      {/* Navigation Bar */}
      <nav className="glass-panel z-10 sticky top-0 px-6 py-4 flex items-center justify-between">
        <div className="flex items-center space-x-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-electric to-violet flex items-center justify-center shadow-lg shadow-electric/20">
            <MessageSquare className="w-5 h-5 text-white" />
          </div>
          <h1 className="text-xl font-bold tracking-tight">
            Neuro<span className="text-gradient">Bot</span>
          </h1>
        </div>
        
        <div className="flex space-x-2 bg-black/20 p-1 rounded-lg border border-white/5">
          <button 
            onClick={() => setActiveTab('chat')}
            className={`px-4 py-2 rounded-md text-sm font-medium transition-all duration-300 flex items-center space-x-2 ${activeTab === 'chat' ? 'bg-white/10 text-white shadow-sm' : 'text-white/60 hover:text-white hover:bg-white/5'}`}
          >
            <MessageSquare className="w-4 h-4" />
            <span>Chat</span>
          </button>
          <button 
            onClick={() => setActiveTab('dashboard')}
            className={`px-4 py-2 rounded-md text-sm font-medium transition-all duration-300 flex items-center space-x-2 ${activeTab === 'dashboard' ? 'bg-white/10 text-white shadow-sm' : 'text-white/60 hover:text-white hover:bg-white/5'}`}
          >
            <BarChart2 className="w-4 h-4" />
            <span>Analytics</span>
          </button>
        </div>
      </nav>

      {/* Main Content Area */}
      <main className="flex-1 overflow-hidden relative z-0 flex flex-col p-4 md:p-6 lg:p-8">
        <div className="flex-1 w-full max-w-6xl mx-auto glass-panel rounded-2xl overflow-hidden flex flex-col animate-fade-in">
          {activeTab === 'chat' ? <ChatPage /> : <DashboardPage />}
        </div>
      </main>
    </div>
  );
}

export default App;
