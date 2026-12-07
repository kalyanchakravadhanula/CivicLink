import React, { useState, useRef, useEffect } from 'react';
import { Bot, X, Send, Sparkles } from 'lucide-react';
import { queryChatbot } from '../api/chatbot';

export const ChatbotWidget = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState([
    {
      sender: 'bot',
      text: 'Hello! I am CivicAssistant. How can I help you with civic complaints, SLAs, or municipal services today?',
      time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    }
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    if (isOpen) scrollToBottom();
  }, [messages, isOpen]);

  const handleSend = async (customText = null) => {
    const textToSend = customText || input;
    if (!textToSend.trim()) return;

    const userMsg = {
      sender: 'user',
      text: textToSend,
      time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };

    setMessages(prev => [...prev, userMsg]);
    if (!customText) setInput('');
    setLoading(true);

    try {
      const res = await queryChatbot(textToSend);
      const botMsg = {
        sender: 'bot',
        text: res.reply,
        source: res.source,
        time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      };
      setMessages(prev => [...prev, botMsg]);
    } catch (err) {
      setMessages(prev => [...prev, {
        sender: 'bot',
        text: 'Sorry, I am having trouble connecting to the civic knowledge service. Please try again.',
        time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      }]);
    } finally {
      setLoading(false);
    }
  };

  const quickPrompts = [
    'How do I report a pothole?',
    'What are the complaint SLAs?',
    'Show emergency helpline numbers',
    'How is garbage collection handled?'
  ];

  return (
    <>
      {/* Floating Launcher Button */}
      {!isOpen && (
        <button onClick={() => setIsOpen(true)} className="chat-fab" aria-label="Open CivicAssistant chat">
          <Bot size={20} />
          <span className="chat-fab-label">Civic AI Helper</span>
        </button>
      )}

      {/* Chatbot Panel */}
      {isOpen && (
        <div className="chat-panel" role="dialog" aria-label="CivicAssistant chat">
          {/* Header */}
          <div className="chat-header">
            <div className="chat-header-main">
              <div className="chat-header-icon"><Bot size={19} /></div>
              <div>
                <h3 className="chat-title">
                  CivicAssistant <Sparkles size={12} color="#8fc1f0" />
                </h3>
                <span className="chat-status">
                  <span className="chat-status-dot" /> Municipal FAQ assistant
                </span>
              </div>
            </div>
            <button onClick={() => setIsOpen(false)} className="chat-close" aria-label="Close chat">
              <X size={18} />
            </button>
          </div>

          {/* Messages Feed */}
          <div className="chat-body">
            {messages.map((m, idx) => (
              <div key={idx} className={`chat-row ${m.sender === 'user' ? 'user' : ''}`}>
                <div className={`chat-bubble ${m.sender === 'user' ? 'user' : 'bot'}`}>
                  <p>{m.text}</p>
                  {m.source && (
                    <span className="chat-source">
                      Source: {m.source === 'GEMINI_AI' ? 'Gemini AI' : 'CivicLink knowledge base'}
                    </span>
                  )}
                </div>
                <span className="chat-time">{m.time}</span>
              </div>
            ))}
            {loading && (
              <div className="chat-typing">
                <span className="spinner spinner-sm" />
                Thinking&hellip;
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Quick Shortcuts */}
          <div className="chat-quick">
            {quickPrompts.map((prompt, idx) => (
              <button key={idx} className="chat-quick-btn" onClick={() => handleSend(prompt)}>
                {prompt}
              </button>
            ))}
          </div>

          {/* Input Form */}
          <div className="chat-form">
            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleSend();
              }}
              style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', width: '100%' }}
            >
              <input
                type="text"
                className="chat-input"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask about complaints, SLAs..."
              />
              <button
                type="submit"
                className="chat-send"
                disabled={loading || !input.trim()}
                aria-label="Send message"
              >
                <Send size={15} />
              </button>
            </form>
          </div>
        </div>
      )}
    </>
  );
};

export default ChatbotWidget;
