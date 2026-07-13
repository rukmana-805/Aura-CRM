import React from 'react';
import Header from './components/Header';
import FormPanel from './components/FormPanel';
import ChatPanel from './components/ChatPanel';
import './App.css';

export default function App() {
  return (
    <div className="app-container">
      <Header />
      <main className="app-workspace">
        <section className="left-panel">
          <FormPanel />
        </section>
        <section className="right-panel">
          <ChatPanel />
        </section>
      </main>
    </div>
  );
}
