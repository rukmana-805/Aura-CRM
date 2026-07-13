import React, { useState, useEffect, useRef } from 'react';
import { useSelector, useDispatch } from 'react-redux';
import { 
  addChatMessage, 
  setLoading, 
  setFormState, 
  setToolsCalled 
} from '../store/interactionSlice';
import { Send, Sparkles, Terminal, ChevronDown, ChevronUp } from 'lucide-react';

const API_BASE = "http://localhost:8000";

export default function ChatPanel() {
  const dispatch = useDispatch();
  const chatHistory = useSelector((state) => state.interaction.chatHistory);
  const isLoading = useSelector((state) => state.interaction.isLoading);
  const toolsCalled = useSelector((state) => state.interaction.toolsCalled);
  const formState = useSelector((state) => state.interaction.formState);

  const [input, setInput] = useState('');
  const [expandedToolIndex, setExpandedToolIndex] = useState(null);
  
  const messagesEndRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [chatHistory, isLoading]);

  const handleSend = async (e) => {
    if (e) e.preventDefault();
    if (!input.trim() || isLoading) return;

    const userMessage = input.trim();
    setInput('');
    
    dispatch(addChatMessage({ sender: 'user', text: userMessage }));
    dispatch(setLoading(true));

    try {
      const response = await fetch(`${API_BASE}/api/agent/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: userMessage,
          form_state: formState,
          chat_history: chatHistory.slice(-10)
        })
      });

      if (!response.ok) {
        throw new Error('API server unreachable');
      }

      const data = await response.json();
      
      dispatch(setFormState(data.form_state));
      dispatch(setToolsCalled(data.tools_called));
      
      dispatch(addChatMessage({ 
        sender: 'assistant', 
        text: data.reply,
        tools: data.tools_called 
      }));
    } catch (err) {
      console.error(err);
      dispatch(addChatMessage({ 
        sender: 'assistant', 
        text: "Sorry, I had trouble connecting to the backend agent server. Please make sure the FastAPI server is running on port 8000." 
      }));
    } finally {
      dispatch(setLoading(false));
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const toggleToolDetails = (index) => {
    setExpandedToolIndex(expandedToolIndex === index ? null : index);
  };

  return (
    <div className="glass-panel chat-container">
      <div className="panel-header">
        <h2 className="panel-title">
          <Sparkles size={18} className="text-accent animate-pulse" />
          <span>AI Assistant</span>
        </h2>
      </div>

      <div className="chat-messages">
        {chatHistory.map((msg, index) => (
          <div key={index} style={{ display: 'flex', flexDirection: 'column', width: '100%' }}>
            <div className={`message-bubble ${msg.sender}`}>
              {msg.text}
              
              {msg.tools && msg.tools.length > 0 && (
                <div className="tool-logs-container">
                  <div style={{ fontSize: '11px', fontWeight: '600', color: 'var(--text-secondary)', display: 'flex', alignItems: 'center', gap: '4px', marginBottom: '4px' }}>
                    <Terminal size={12} /> Executed Agent Tools:
                  </div>
                  {msg.tools.map((tool, tIdx) => {
                    const uniqueKey = `${index}-${tIdx}`;
                    const isExpanded = expandedToolIndex === uniqueKey;
                    return (
                      <div key={tIdx} style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                        <div 
                          className="tool-log-badge" 
                          onClick={() => toggleToolDetails(uniqueKey)}
                          style={{ cursor: 'pointer' }}
                        >
                          <span>{tool.name}</span>
                          {isExpanded ? <ChevronUp size={10} /> : <ChevronDown size={10} />}
                        </div>
                        {isExpanded && (
                          <div className="tool-log-details">
                            <div><strong>Args:</strong> {JSON.stringify(tool.args)}</div>
                            <div style={{ marginTop: '4px' }}><strong>Result:</strong> {tool.result}</div>
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </div>
        ))}
        
        {isLoading && (
          <div className="chat-loading">
            <Sparkles size={14} className="animate-spin text-accent" />
            <span>Agent thinking</span>
            <div className="dot-loading">
              <span></span>
              <span></span>
              <span></span>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      <form className="chat-input-area" onSubmit={handleSend}>
        <div className="chat-input-wrapper">
          <textarea 
            className="chat-input-field"
            placeholder="Describe interaction (e.g. 'Met with Dr. Connor, she was neutral...')"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
          />
          <button 
            type="submit" 
            className="chat-send-btn"
            disabled={!input.trim() || isLoading}
          >
            <Send size={18} />
          </button>
        </div>
      </form>
    </div>
  );
}
