import React, { useState, useEffect, useRef } from 'react';
import { useSelector, useDispatch } from 'react-redux';
import { 
  updateField, 
  addAttendee, 
  removeAttendee, 
  addMaterial, 
  removeMaterial, 
  addSample, 
  removeSample,
  clearForm,
  setFormState,
  addChatMessage,
  setLoading,
  setToolsCalled
} from '../store/interactionSlice';
import { 
  User, 
  Calendar, 
  Clock, 
  Users, 
  BookOpen, 
  FileText, 
  Heart, 
  Mic, 
  MicOff, 
  Plus, 
  Trash2, 
  Check, 
  Sparkles, 
  FolderPlus,
  Send,
  Loader
} from 'lucide-react';

const API_BASE = "http://localhost:8000";

export default function FormPanel() {
  const dispatch = useDispatch();
  const formState = useSelector((state) => state.interaction.formState);
  
  const [hcpSearch, setHcpSearch] = useState('');
  const [hcpSuggestions, setHcpSuggestions] = useState([]);
  const [showHcpSuggestions, setShowHcpSuggestions] = useState(false);
  
  const [materialSearch, setMaterialSearch] = useState('');
  const [materialSuggestions, setMaterialSuggestions] = useState([]);
  const [showMaterialSuggestions, setShowMaterialSuggestions] = useState(false);

  const [sampleSearch, setSampleSearch] = useState('');
  const [sampleSuggestions, setSampleSuggestions] = useState([]);
  const [showSampleSuggestions, setShowSampleSuggestions] = useState(false);
  const [sampleQty, setSampleQty] = useState(1);
  const [selectedSampleName, setSelectedSampleName] = useState('');

  const [attendeeInput, setAttendeeInput] = useState('');

  const [isRecording, setIsRecording] = useState(false);
  const [recordDuration, setRecordDuration] = useState(0);
  const [voiceStatus, setVoiceStatus] = useState('');
  const recordingTimer = useRef(null);

  const [saveStatus, setSaveStatus] = useState(null);

  useEffect(() => {
    setHcpSearch(formState.hcp_name || '');
  }, [formState.hcp_name]);

  useEffect(() => {
    if (hcpSearch && showHcpSuggestions && hcpSearch !== formState.hcp_name) {
      const delayDebounce = setTimeout(() => {
        fetch(`${API_BASE}/api/hcps?query=${encodeURIComponent(hcpSearch)}`)
          .then(res => res.json())
          .then(data => setHcpSuggestions(data))
          .catch(err => console.error(err));
      }, 200);
      return () => clearTimeout(delayDebounce);
    } else {
      setHcpSuggestions([]);
    }
  }, [hcpSearch, showHcpSuggestions, formState.hcp_name]);

  useEffect(() => {
    if (materialSearch && showMaterialSuggestions) {
      const delayDebounce = setTimeout(() => {
        fetch(`${API_BASE}/api/materials?query=${encodeURIComponent(materialSearch)}`)
          .then(res => res.json())
          .then(data => {
            setMaterialSuggestions(data.filter(m => m.type === 'material'));
          })
          .catch(err => console.error(err));
      }, 200);
      return () => clearTimeout(delayDebounce);
    } else {
      setMaterialSuggestions([]);
    }
  }, [materialSearch, showMaterialSuggestions]);

  useEffect(() => {
    if (sampleSearch && showSampleSuggestions) {
      const delayDebounce = setTimeout(() => {
        fetch(`${API_BASE}/api/materials?query=${encodeURIComponent(sampleSearch)}`)
          .then(res => res.json())
          .then(data => {
            setSampleSuggestions(data.filter(m => m.type === 'sample'));
          })
          .catch(err => console.error(err));
      }, 200);
      return () => clearTimeout(delayDebounce);
    } else {
      setSampleSuggestions([]);
    }
  }, [sampleSearch, showSampleSuggestions]);

  const handleFieldChange = (field, value) => {
    dispatch(updateField({ field, value }));
  };

  const handleAddAttendee = (e) => {
    if ((e.key === 'Enter' || e.type === 'click') && attendeeInput.trim()) {
      e.preventDefault();
      dispatch(addAttendee(attendeeInput.trim()));
      setAttendeeInput('');
    }
  };

  const startRecording = () => {
    setIsRecording(true);
    setRecordDuration(0);
    setVoiceStatus('Listening to voice note...');
    recordingTimer.current = setInterval(() => {
      setRecordDuration(prev => prev + 1);
    }, 1000);

    setTimeout(() => {
      stopRecording();
    }, 5000);
  };

  const stopRecording = () => {
    if (recordingTimer.current) {
      clearInterval(recordingTimer.current);
      recordingTimer.current = null;
    }
    setIsRecording(false);
    setVoiceStatus('Processing voice transcript...');

    setTimeout(async () => {
      const transcript = "Met with Dr. Sarah Connor today at 2 PM. Discussed Cardiology guidelines. She was very positive. Shared Cardiovascular Guidelines and gave 3 Cardiovax Samples. Agreed to schedule standard follow-up call.";
      
      dispatch(addChatMessage({ sender: 'user', text: `[Voice Note Transcript]: ${transcript}` }));
      dispatch(setLoading(true));

      try {
        const response = await fetch(`${API_BASE}/api/agent/chat`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            message: `Process this voice note transcript and log fields: ${transcript}`,
            form_state: formState,
            chat_history: []
          })
        });

        const data = await response.json();
        dispatch(setFormState(data.form_state));
        dispatch(setToolsCalled(data.tools_called));
        dispatch(addChatMessage({ sender: 'assistant', text: data.reply }));
      } catch (err) {
        console.error("Error processing voice transcript:", err);
      } finally {
        dispatch(setLoading(false));
        setVoiceStatus('Voice note successfully parsed!');
        setTimeout(() => setVoiceStatus(''), 3000);
      }
    }, 1500);
  };

  const handleAddSuggestedFollowUp = (item) => {
    const currentActions = formState.follow_up_actions || '';
    const updatedActions = currentActions 
      ? `${currentActions.trim()}\n- ${item}`
      : `- ${item}`;
    handleFieldChange('follow_up_actions', updatedActions);
  };

  const handleSaveInteraction = async () => {
    setSaveStatus({ type: 'loading', message: 'Saving interaction...' });
    try {
      const response = await fetch(`${API_BASE}/api/interactions`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(formState)
      });
      const data = await response.json();
      if (response.ok) {
        setSaveStatus({ type: 'success', message: 'Interaction saved to DB successfully!' });
        setTimeout(() => {
          setSaveStatus(null);
          dispatch(clearForm());
        }, 3000);
      } else {
        throw new Error(data.detail || 'Failed to save');
      }
    } catch (err) {
      setSaveStatus({ type: 'error', message: err.message });
      setTimeout(() => setSaveStatus(null), 5000);
    }
  };

  return (
    <div className="glass-panel" style={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      <div className="panel-header">
        <h2 className="panel-title">
          <FileText size={18} className="text-accent" />
          <span>Interaction Details</span>
        </h2>
        <button className="btn-secondary" onClick={() => dispatch(clearForm())} style={{ padding: '6px 12px', fontSize: '12px' }}>
          Reset
        </button>
      </div>

      <div className="form-content">
        <div className="form-group autocomplete-container">
          <label className="form-label">HCP Name</label>
          <div style={{ position: 'relative' }}>
            <input 
              type="text" 
              placeholder="Search or select HCP..."
              value={hcpSearch}
              onChange={(e) => {
                setHcpSearch(e.target.value);
                setShowHcpSuggestions(true);
              }}
              onFocus={() => setShowHcpSuggestions(true)}
              onBlur={() => setTimeout(() => setShowHcpSuggestions(false), 200)}
            />
            <User size={16} className="text-muted" style={{ position: 'absolute', right: 12, top: 14 }} />
          </div>
          
          {showHcpSuggestions && hcpSuggestions.length > 0 && (
            <div className="autocomplete-dropdown">
              {hcpSuggestions.map((hcp) => (
                <div 
                  key={hcp.id} 
                  className="autocomplete-item"
                  onMouseDown={() => {
                    handleFieldChange('hcp_name', hcp.name);
                    setHcpSearch(hcp.name);
                    setShowHcpSuggestions(false);
                  }}
                >
                  <div className="autocomplete-item-title">{hcp.name}</div>
                  <div className="autocomplete-item-subtitle">{hcp.specialty} • {hcp.clinic}</div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="grid-2">
          <div className="form-group">
            <label className="form-label">Interaction Type</label>
            <select 
              value={formState.interaction_type || 'Meeting'} 
              onChange={(e) => handleFieldChange('interaction_type', e.target.value)}
            >
              <option value="Meeting">Meeting</option>
              <option value="Call">Call</option>
              <option value="Email">Email</option>
              <option value="Webcast">Webcast</option>
            </select>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' }}>
            <div className="form-group">
              <label className="form-label">Date</label>
              <div style={{ position: 'relative' }}>
                <input 
                  type="date" 
                  value={formState.date || ''} 
                  onChange={(e) => handleFieldChange('date', e.target.value)} 
                  style={{ paddingRight: '8px' }}
                />
              </div>
            </div>
            <div className="form-group">
              <label className="form-label">Time</label>
              <div style={{ position: 'relative' }}>
                <input 
                  type="time" 
                  value={formState.time || ''} 
                  onChange={(e) => handleFieldChange('time', e.target.value)}
                />
              </div>
            </div>
          </div>
        </div>

        <div className="form-group">
          <label className="form-label">Attendees</label>
          <div style={{ display: 'flex', gap: 8 }}>
            <input 
              type="text" 
              placeholder="Enter attendee name..."
              value={attendeeInput}
              onChange={(e) => setAttendeeInput(e.target.value)}
              onKeyDown={handleAddAttendee}
            />
            <button className="btn-secondary" onClick={handleAddAttendee} style={{ padding: '0 16px' }}>
              <Plus size={16} />
            </button>
          </div>
          <div className="items-list" style={{ marginTop: '8px' }}>
            {formState.attendees.length === 0 ? (
              <span className="text-muted" style={{ fontSize: '13px', marginLeft: '6px' }}>No attendees added.</span>
            ) : (
              formState.attendees.map((att, i) => (
                <span key={i} className="item-badge">
                  <span>{att}</span>
                  <button className="item-remove" onClick={() => dispatch(removeAttendee(att))}>
                    <Trash2 size={10} />
                  </button>
                </span>
              ))
            )}
          </div>
        </div>

        <div className="form-group">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <label className="form-label">Topics Discussed</label>
            <span className="form-label text-accent" style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
              <Sparkles size={11} /> Voice Dictation Supported
            </span>
          </div>
          <textarea 
            rows="3" 
            placeholder="Enter key discussion points..."
            value={formState.topics_discussed || ''}
            onChange={(e) => handleFieldChange('topics_discussed', e.target.value)}
          />
          
          <div className="voice-memo-bar">
            <div className="voice-memo-status">
              {isRecording ? (
                <>
                  <div className="voice-pulse-dot animate-pulse"></div>
                  <span>{voiceStatus} ({recordDuration}s)</span>
                </>
              ) : (
                <span>{voiceStatus || 'Summarize from Voice Note (Requires Consent)'}</span>
              )}
            </div>
            <button 
              className={`voice-btn-mic ${isRecording ? 'active' : ''}`}
              onClick={isRecording ? stopRecording : startRecording}
              title={isRecording ? "Stop Recording" : "Start Voice Recording"}
            >
              {isRecording ? <MicOff size={16} /> : <Mic size={16} />}
            </button>
          </div>
        </div>

        <div className="form-section-title">
          <FolderPlus size={14} />
          <span>Shared Materials & Samples</span>
        </div>

        <div className="grid-2">
          <div className="form-group autocomplete-container">
            <label className="form-label">Materials Shared</label>
            <input 
              type="text" 
              placeholder="Search & add materials..."
              value={materialSearch}
              onChange={(e) => {
                setMaterialSearch(e.target.value);
                setShowMaterialSuggestions(true);
              }}
              onFocus={() => setShowMaterialSuggestions(true)}
              onBlur={() => setTimeout(() => setShowMaterialSuggestions(false), 200)}
            />
            {showMaterialSuggestions && materialSuggestions.length > 0 && (
              <div className="autocomplete-dropdown">
                {materialSuggestions.map((m) => (
                  <div 
                    key={m.id} 
                    className="autocomplete-item"
                    onMouseDown={() => {
                      dispatch(addMaterial(m.name));
                      setMaterialSearch('');
                      setShowMaterialSuggestions(false);
                    }}
                  >
                    <div className="autocomplete-item-title">{m.name}</div>
                    <div className="autocomplete-item-subtitle">Stock: {m.stock}</div>
                  </div>
                ))}
              </div>
            )}
            
            <div className="items-list" style={{ marginTop: '8px' }}>
              {formState.materials_shared.length === 0 ? (
                <span className="text-muted" style={{ fontSize: '13px', marginLeft: '6px' }}>No materials added.</span>
              ) : (
                formState.materials_shared.map((m, i) => (
                  <span key={i} className="item-badge">
                    <span>{m}</span>
                    <button className="item-remove" onClick={() => dispatch(removeMaterial(m))}>
                      <Trash2 size={10} />
                    </button>
                  </span>
                ))
              )}
            </div>
          </div>

          <div className="form-group autocomplete-container">
            <label className="form-label">Samples Distributed</label>
            <div style={{ display: 'flex', gap: '6px' }}>
              <input 
                type="text" 
                placeholder="Search sample..."
                value={sampleSearch}
                onChange={(e) => {
                  setSampleSearch(e.target.value);
                  setShowSampleSuggestions(true);
                }}
                onFocus={() => setShowSampleSuggestions(true)}
                onBlur={() => setTimeout(() => setShowSampleSuggestions(false), 200)}
                style={{ flex: 2 }}
              />
              <input 
                type="number" 
                min="1" 
                value={sampleQty} 
                onChange={(e) => setSampleQty(parseInt(e.target.value) || 1)}
                style={{ flex: 1, minWidth: '50px', textAlign: 'center' }}
              />
              <button 
                className="btn-secondary" 
                onClick={() => {
                  if (selectedSampleName) {
                    dispatch(addSample({ name: selectedSampleName, quantity: sampleQty }));
                    setSampleSearch('');
                    setSelectedSampleName('');
                    setSampleQty(1);
                  }
                }}
                disabled={!selectedSampleName}
                style={{ padding: '0 12px' }}
              >
                Add
              </button>
            </div>

            {showSampleSuggestions && sampleSuggestions.length > 0 && (
              <div className="autocomplete-dropdown">
                {sampleSuggestions.map((m) => (
                  <div 
                    key={m.id} 
                    className="autocomplete-item"
                    onMouseDown={() => {
                      setSelectedSampleName(m.name);
                      setSampleSearch(m.name);
                      setShowSampleSuggestions(false);
                    }}
                  >
                    <div className="autocomplete-item-title">{m.name}</div>
                    <div className="autocomplete-item-subtitle">Stock: {m.stock}</div>
                  </div>
                ))}
              </div>
            )}

            <div className="items-list" style={{ marginTop: '8px' }}>
              {formState.samples_distributed.length === 0 ? (
                <span className="text-muted" style={{ fontSize: '13px', marginLeft: '6px' }}>No samples added.</span>
              ) : (
                formState.samples_distributed.map((s, i) => (
                  <span key={i} className="item-badge sample">
                    <span>{s.name} ({s.quantity})</span>
                    <button className="item-remove" onClick={() => dispatch(removeSample(s.name))}>
                      <Trash2 size={10} />
                    </button>
                  </span>
                ))
              )}
            </div>
          </div>
        </div>

        <div className="form-group">
          <label className="form-label">Observed/Inferred HCP Sentiment</label>
          <div className="sentiment-group">
            {['Positive', 'Neutral', 'Negative'].map((sent) => (
              <div 
                key={sent} 
                className={`sentiment-option ${sent.toLowerCase()} ${formState.observed_sentiment === sent ? 'active' : ''}`}
                onClick={() => handleFieldChange('observed_sentiment', sent)}
              >
                <Heart size={14} fill={formState.observed_sentiment === sent ? 'currentColor' : 'none'} />
                <span>{sent}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="form-group">
          <label className="form-label">Outcomes</label>
          <textarea 
            rows="2" 
            placeholder="Key outcomes or agreements..."
            value={formState.outcomes || ''}
            onChange={(e) => handleFieldChange('outcomes', e.target.value)}
          />
        </div>

        <div className="form-group">
          <label className="form-label">Follow-up Actions</label>
          <textarea 
            rows="2" 
            placeholder="Enter next steps or tasks..."
            value={formState.follow_up_actions || ''}
            onChange={(e) => handleFieldChange('follow_up_actions', e.target.value)}
          />
        </div>

        <div className="form-group">
          <label className="form-label text-accent" style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <Sparkles size={13} /> AI Suggested Follow-ups
          </label>
          <div className="sug-list">
            {(!formState.ai_suggested_follow_ups || formState.ai_suggested_follow_ups.length === 0) ? (
              <span className="text-muted" style={{ fontSize: '13px', fontStyle: 'italic', paddingLeft: 4 }}>
                AI recommendations will appear here once topics and outcomes are processed.
              </span>
            ) : (
              formState.ai_suggested_follow_ups.map((sug, i) => (
                <div key={i} className="sug-item">
                  <span className="sug-text">{sug}</span>
                  <button className="sug-add-btn" onClick={() => handleAddSuggestedFollowUp(sug)}>
                    <Plus size={12} /> Add to Actions
                  </button>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      <div className="form-footer">
        {saveStatus && (
          <div 
            style={{ 
              marginRight: 'auto', 
              display: 'flex', 
              alignItems: 'center', 
              gap: 8, 
              fontSize: '13px',
              color: saveStatus.type === 'error' ? 'var(--danger)' : saveStatus.type === 'success' ? 'var(--success)' : 'var(--text-secondary)'
            }}
          >
            {saveStatus.type === 'loading' && <Loader className="animate-spin" size={14} />}
            {saveStatus.type === 'success' && <Check size={14} />}
            <span>{saveStatus.message}</span>
          </div>
        )}
        <button className="btn-secondary" onClick={() => dispatch(clearForm())}>
          Clear
        </button>
        <button className="btn-primary" onClick={handleSaveInteraction}>
          Save Interaction
        </button>
      </div>
    </div>
  );
}
