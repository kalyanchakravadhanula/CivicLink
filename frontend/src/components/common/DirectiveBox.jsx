import React, { useState } from 'react';
import { Send } from 'lucide-react';
import { complaintService } from '../../services/complaintService';

export const DirectiveBox = ({ complaintId, onSent }) => {
  const [message, setMessage] = useState('');
  const [note, setNote] = useState('');
  const [busy, setBusy] = useState(false);

  const send = async (e) => {
    e.preventDefault();
    setBusy(true);
    setNote('');
    try {
      await complaintService.sendDirective(complaintId, message.trim());
      setMessage('');
      setNote('Directive sent to the department.');
      onSent?.();
    } catch (err) {
      setNote(err.response?.data?.error || 'Could not send the directive.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="card" onSubmit={send}>
      <h3 className="card-title" style={{ marginBottom: '0.7rem' }}><Send size={17} /> Issue Directive</h3>
      <textarea className="form-control" rows={2} minLength={10} maxLength={500} required
        aria-label="Directive to the department"
        placeholder="e.g. Inspect today and report the action taken."
        value={message} onChange={(e) => setMessage(e.target.value)} />
      <div className="action-row">
        <button className="btn btn-primary" disabled={busy}>{busy ? 'Sending...' : 'Send Directive'}</button>
        {note && <span className="muted text-sm" role="status">{note}</span>}
      </div>
    </form>
  );
};
