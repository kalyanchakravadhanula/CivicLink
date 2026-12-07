import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { useAutoRefresh } from '../../hooks/useAutoRefresh';
import { complaintService } from '../../services/complaintService';
import { MetricCard } from '../../components/cards/MetricCard';
import { ComplaintCard } from '../../components/cards/ComplaintCard';
import { ClipboardList, Wrench, CheckCircle2, Upload, AlertTriangle } from 'lucide-react';

// Field Employee work queue: shows only tasks assigned to this employee
// (server-side queryset already scopes to assigned_field_employee/citizen;
// the client filter refines to tasks actually assigned to the badge).
export const FieldEmployeeDashboard = () => {
  const { user } = useAuth();
  const [tasks, setTasks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [actionError, setActionError] = useState('');

  const fetchTasks = async (quiet = false) => {
    if (!quiet) setLoading(true);
    try {
      const data = await complaintService.getComplaints();
      const list = data.results || data;
      setTasks(list.filter(t => t.assigned_field_employee === user?.id));
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTasks();
  }, []);

  useAutoRefresh(fetchTasks);

  const runAction = async (fn, id, ...args) => {
    setActionError('');
    try {
      await fn(id, ...args);
      fetchTasks();
    } catch (err) {
      setActionError(err.response?.data?.error || 'Action failed. It may not be allowed from the current status.');
    }
  };

  const handleUploadProof = async (task, file) => {
    if (!file) return;
    setActionError('');
    try {
      await complaintService.uploadEvidence(task.id, file, 'RESOLUTION');
      fetchTasks();
    } catch (err) {
      setActionError(err.response?.data?.error || 'Failed to upload proof image.');
    }
  };

  const activeTasks = tasks.filter(t => ['ASSIGNED', 'IN_PROGRESS', 'FIELD_WORK'].includes(t.status));
  const resolvedTasks = tasks.filter(t => ['RESOLVED', 'CITIZEN_FEEDBACK', 'CLOSED'].includes(t.status));

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h2 className="page-title">Field Work Queue</h2>
          <p className="page-sub">
            On-site tasks assigned to <strong style={{ color: 'var(--cl-text)' }}>{user?.first_name || user?.username}</strong>.
            Update status and upload photo proof as you work.
          </p>
        </div>
      </div>

      <div className="kpi-grid">
        <MetricCard title="Assigned To Me" value={activeTasks.length} subtitle="Open field tasks" icon={ClipboardList} color="#1565c0" />
        <MetricCard title="Underway" value={tasks.filter(t => ['IN_PROGRESS', 'FIELD_WORK'].includes(t.status)).length} subtitle="Work in progress" icon={Wrench} color="#c05621" />
        <MetricCard title="Completed" value={resolvedTasks.length} subtitle="Resolved field tasks" icon={CheckCircle2} color="#1e7b45" />
      </div>

      {actionError && (
        <div className="alert alert-error">
          <AlertTriangle size={17} /> {actionError}
        </div>
      )}

      {loading ? (
        <div className="loading-state" role="status">
          <span className="spinner" />
          <span>Loading field tasks&hellip;</span>
        </div>
      ) : tasks.length === 0 ? (
        <div className="card">
          <div className="empty-state">
            <span className="empty-icon"><ClipboardList size={24} /></span>
            <p>No tasks are currently assigned to you.</p>
          </div>
        </div>
      ) : (
        <div className="stack">
          {tasks.map((task) => (
            <div key={task.id} className="card" style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              <ComplaintCard complaint={task} showActions={false} />

              <div className="action-row" style={{ marginTop: 0 }}>
                <Link className="btn btn-secondary" to={`/complaints/${task.id}`}>View Details</Link>
                {task.status === 'ASSIGNED' && (
                  <button className="btn btn-primary" onClick={() => runAction(complaintService.acceptComplaint, task.id)}>
                    Start Work
                  </button>
                )}
                {task.status === 'IN_PROGRESS' && (
                  <button className="btn btn-primary" onClick={() => runAction(complaintService.updateStatus, task.id, 'FIELD_WORK', 'On-site field work started.')}>
                    <Wrench size={16} /> Begin On-Site Work
                  </button>
                )}

                {['IN_PROGRESS', 'FIELD_WORK'].includes(task.status) && (
                  <>
                    <label className="btn btn-secondary" style={{ cursor: 'pointer' }}>
                      <Upload size={15} /> Upload Proof Photo
                      <input type="file" accept="image/*" style={{ display: 'none' }} onChange={(e) => handleUploadProof(task, e.target.files?.[0])} />
                    </label>
                    <button className="btn btn-success" onClick={() => runAction(complaintService.resolveComplaint, task.id, 'Work completed on site and verified.')}>
                      <CheckCircle2 size={16} /> Mark Resolved
                    </button>
                  </>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default FieldEmployeeDashboard;
