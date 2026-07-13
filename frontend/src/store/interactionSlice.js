import { createSlice } from '@reduxjs/toolkit';

const initialFormState = {
  hcp_name: '',
  interaction_type: 'Meeting',
  date: new Date().toISOString().split('T')[0],
  time: new Date().toTimeString().split(' ')[0].substring(0, 5),
  attendees: [],
  topics_discussed: '',
  materials_shared: [],
  samples_distributed: [],
  observed_sentiment: 'Neutral',
  outcomes: '',
  follow_up_actions: '',
  ai_suggested_follow_ups: []
};

const initialState = {
  formState: initialFormState,
  chatHistory: [
    {
      sender: 'assistant',
      text: "Hello! I am your AI CRM Assistant. You can describe your HCP interaction in plain text here (e.g., 'Met with Dr. Sarah Connor today at 2 PM. Discussed Cardiology guidelines. Positive sentiment. Shared Cardiovascular Guidelines.') or ask me to search HCPs and modify fields."
    }
  ],
  toolsCalled: [],
  isLoading: false
};

const interactionSlice = createSlice({
  name: 'interaction',
  initialState,
  reducers: {
    updateField: (state, action) => {
      const { field, value } = action.payload;
      state.formState[field] = value;
    },
    addAttendee: (state, action) => {
      const name = action.payload;
      if (name && !state.formState.attendees.includes(name)) {
        state.formState.attendees.push(name);
      }
    },
    removeAttendee: (state, action) => {
      const name = action.payload;
      state.formState.attendees = state.formState.attendees.filter(a => a !== name);
    },
    addMaterial: (state, action) => {
      const name = action.payload;
      if (name && !state.formState.materials_shared.includes(name)) {
        state.formState.materials_shared.push(name);
      }
    },
    removeMaterial: (state, action) => {
      const name = action.payload;
      state.formState.materials_shared = state.formState.materials_shared.filter(m => m !== name);
    },
    addSample: (state, action) => {
      const { name, quantity } = action.payload;
      const existing = state.formState.samples_distributed.find(s => s.name === name);
      if (existing) {
        existing.quantity += parseInt(quantity, 10);
      } else {
        state.formState.samples_distributed.push({ name, quantity: parseInt(quantity, 10) });
      }
    },
    removeSample: (state, action) => {
      const name = action.payload;
      state.formState.samples_distributed = state.formState.samples_distributed.filter(s => s.name !== name);
    },
    addSuggestedFollowUp: (state, action) => {
      const followUp = action.payload;
      if (!state.formState.ai_suggested_follow_ups.includes(followUp)) {
        state.formState.ai_suggested_follow_ups.push(followUp);
      }
    },
    removeSuggestedFollowUp: (state, action) => {
      const followUp = action.payload;
      state.formState.ai_suggested_follow_ups = state.formState.ai_suggested_follow_ups.filter(s => s !== followUp);
    },
    addChatMessage: (state, action) => {
      state.chatHistory.push(action.payload);
    },
    setLoading: (state, action) => {
      state.isLoading = action.payload;
    },
    setToolsCalled: (state, action) => {
      state.toolsCalled = action.payload;
    },
    setFormState: (state, action) => {
      const merged = { ...initialFormState, ...action.payload };
      state.formState = merged;
    },
    clearForm: (state) => {
      state.formState = {
        ...initialFormState,
        date: new Date().toISOString().split('T')[0],
        time: new Date().toTimeString().split(' ')[0].substring(0, 5)
      };
      state.toolsCalled = [];
    }
  }
});

export const {
  updateField,
  addAttendee,
  removeAttendee,
  addMaterial,
  removeMaterial,
  addSample,
  removeSample,
  addSuggestedFollowUp,
  removeSuggestedFollowUp,
  addChatMessage,
  setLoading,
  setToolsCalled,
  setFormState,
  clearForm
} = interactionSlice.actions;

export default interactionSlice.reducer;
