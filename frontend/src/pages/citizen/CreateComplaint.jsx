import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { complaintService, COMPLAINT_CATEGORIES } from '../../services/complaintService';
import api from '../../services/api';
import { FilePlus, MapPin, Upload, Sparkles, AlertCircle, CheckCircle2 } from 'lucide-react';

// Files a real complaint through the verified backend contract:
//  1. debounced real AI preview (POST /api/ai/predict-priority/ + suggest-department/)
//  2. advisory moderation check (POST /api/moderation/check/)
//  3. duplicate check (POST /api/complaints/check_duplicates/)
//  4. JSON create, then evidence photos uploaded via the evidence endpoint.
export const CreateComplaint = () => {
  const [areas, setAreas] = useState([]);
  const [categories] = useState(COMPLAINT_CATEGORIES);
  const [formData, setFormData] = useState({
    title: '',
    description: '',
    location: '',
    category: '',
    address_details: '',
    is_public: true
  });
  const [coords, setCoords] = useState(null); // {latitude, longitude} — only real GPS fixes
  const [files, setFiles] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  // Real AI preview (server-side model, debounced)
  const [aiPreview, setAiPreview] = useState(null); // {priority, confidence_percentage}
  const [aiDept, setAiDept] = useState(null);       // {department_id, department_name}
  const [aiBusy, setAiBusy] = useState(false);
  const aiTimer = useRef(null);

  // Duplicate + moderation advisory state
  const [duplicates, setDuplicates] = useState(null); // null = not checked, [] = none
  const [moderation, setModeration] = useState(null);
  const [forceSubmit, setForceSubmit] = useState(false);

  const navigate = useNavigate();

  useEffect(() => {
    complaintService.getAreas().then(setAreas).catch(console.error);
  }, []);

  // Debounced REAL AI analysis whenever the text settles
  useEffect(() => {
    const text = `${formData.title} ${formData.description}`.trim();
    if (text.length < 12) {
      setAiPreview(null);
      setAiDept(null);
      return;
    }
    if (aiTimer.current) clearTimeout(aiTimer.current);
    aiTimer.current = setTimeout(async () => {
      setAiBusy(true);
      try {
        const [prio, dept] = await Promise.all([
          api.post('/ai/predict-priority/', { text }),
          api.post('/ai/suggest-department/', { text })
        ]);
        setAiPreview(prio.data);
        setAiDept(dept.data);
      } catch (err) {
        console.error('AI preview failed', err);
      } finally {
        setAiBusy(false);
      }
    }, 700);
    return () => clearTimeout(aiTimer.current);
  }, [formData.title, formData.description]);

  const handleGeolocate = () => {
    setError('');
    if (!navigator.geolocation) {
      setError('Geolocation is not supported by this browser.');
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => setCoords({ latitude: pos.coords.latitude, longitude: pos.coords.longitude }),
      () => setError('Could not read your location. You can still submit with the written address.')
    );
  };

  const handleFileChange = (e) => {
    setFiles(Array.from(e.target.files || []));
  };

  const buildPayload = () => {
    const payload = {
      title: formData.title.trim(),
      description: formData.description.trim(),
      category: formData.category,
      is_public: formData.is_public
    };
    payload.location = Number(formData.location);
    if (formData.address_details.trim()) payload.address_details = formData.address_details.trim();
    if (coords) {
      payload.latitude = coords.latitude;
      payload.longitude = coords.longitude;
    }
    return payload;
  };

  const submitComplaint = async (allowDuplicates) => {
    setLoading(true);
    setError('');
    try {
      const payload = buildPayload();

      // Advisory moderation check (server-side, same rules as the moderation app)
      try {
        const mod = await api.post('/moderation/check/', {
          title: payload.title, description: payload.description
        });
        setModeration(mod.data);
        if (mod.data.is_profane && !allowDuplicates) {
          setForceSubmit(false);
          setError('The moderation check flagged inappropriate wording. Please revise the text, or submit again to override.');
          return;
        }
      } catch (modErr) {
        console.error('Moderation check failed', modErr); // advisory only
      }

      // Duplicate check (real TF-IDF service)
      if (!allowDuplicates) {
        try {
          const dup = await complaintService.checkDuplicates(payload.title, payload.description);
          setDuplicates(dup);
          if (dup && dup.length > 0) {
            setForceSubmit(false);
            setError(`Possible duplicates found (${dup.length}). Review them below and submit again to file anyway.`);
            return;
          }
        } catch (dupErr) {
          console.error('Duplicate check failed', dupErr); // advisory only
        }
      }

      const created = await complaintService.createComplaint(payload);

      // Upload initial evidence photos (separate real endpoint; complaint already exists)
      let failedPhotos = 0;
      for (const file of files) {
        try {
          await complaintService.uploadEvidence(created.id, file, 'SUBMISSION');
        } catch (upErr) {
          console.error('Evidence upload failed', upErr);
          failedPhotos += 1;
        }
      }

      setSuccess(`Complaint filed: ${created.ticket_number}` + (failedPhotos
        ? `. ${failedPhotos} photo(s) could not be uploaded (images up to 5 MB only).`
        : ''));
      setTimeout(() => navigate('/my-complaints'), failedPhotos ? 4000 : 1200);
    } catch (err) {
      const data = err.response?.data;
      if (data) {
        const msg = typeof data === 'object' && !Array.isArray(data)
          ? Object.entries(data).map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(', ') : v}`).join(' | ')
          : (Array.isArray(data) ? data.join(', ') : String(data));
        setError(msg);
      } else {
        setError('Failed to submit complaint. Is the backend running?');
      }
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    setDuplicates(null);

    if (!formData.category) {
      setError('Please select a category.');
      return;
    }
    if (!formData.location) {
      setError('Please select your district and area.');
      return;
    }
    if (formData.title.trim().length < 5 || formData.description.trim().length < 10) {
      setError('Please provide a meaningful title (5+ chars) and description (10+ chars).');
      return;
    }
    setForceSubmit(true);
    await submitComplaint(false);
  };

  const handleForceSubmit = async () => {
    setError('');
    await submitComplaint(true);
  };

  return (
    <div className="page" style={{ maxWidth: '760px', margin: '0 auto', width: '100%' }}>
      <div className="card" style={{ padding: '1.9rem 2rem' }}>
        <div className="card-title-row">
          <h2 className="card-title" style={{ fontSize: '1.3rem' }}>
            <span className="service-icon"><FilePlus size={19} /></span>
            Register Civic Complaint
          </h2>
          <span className="badge badge-plain">AI triage runs server-side on submit</span>
        </div>

        {error && (
          <div className="alert alert-error">
            <AlertCircle size={17} />
            <div>
              <span>{error}</span>
              {duplicates && duplicates.length > 0 && (
                <ul style={{ marginTop: '0.5rem', paddingLeft: '1.1rem' }}>
                  {duplicates.slice(0, 3).map((d, i) => (
                    <li key={i} style={{ marginBottom: '0.2rem' }}>
                      {d.title || d.ticket_number} — {d.similarity_score != null ? `${Math.round(d.similarity_score * 100)}%` : (d.similarity_percentage || '')} similar
                    </li>
                  ))}
                </ul>
              )}
              {forceSubmit && ((duplicates && duplicates.length > 0) || (moderation && moderation.is_profane)) && (
                <button className="btn btn-danger btn-sm" style={{ marginTop: '0.6rem' }} onClick={handleForceSubmit}>
                  Submit Anyway
                </button>
              )}
            </div>
          </div>
        )}

        {success && (
          <div className="alert alert-success">
            <CheckCircle2 size={17} /> {success}
          </div>
        )}

        {/* Real AI preview panel */}
        {(aiPreview || aiDept) && (
          <div className="alert alert-info" style={{ alignItems: 'center', flexWrap: 'wrap' }}>
            <Sparkles size={16} />
            {aiPreview && (
              <span>AI predicted priority: <strong>{aiPreview.priority}</strong> ({aiPreview.confidence_percentage} confidence)</span>
            )}
            {aiDept?.department_id && (
              <span>AI thinks this concerns: <strong>{aiDept.department_name}</strong> (your category decides routing)</span>
            )}
            {aiBusy && <span className="faint">analyzing&hellip;</span>}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label">Complaint Title</label>
            <input
              type="text"
              className="form-control"
              placeholder="e.g. Open Manhole Cover / Broken Pipe Leak"
              value={formData.title}
              onChange={(e) => setFormData({ ...formData, title: e.target.value })}
              required
              minLength={5}
            />
          </div>

          <div className="form-group">
            <label className="form-label">Description</label>
            <textarea
              className="form-control"
              rows={5}
              placeholder="Describe the issue, when you noticed it, and any safety concerns..."
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
              required
              minLength={10}
            />
          </div>

          <div className="form-row-2">
            <div className="form-group">
              <label className="form-label">Category *</label>
              <select
                className="form-control"
                value={formData.category}
                onChange={(e) => setFormData({ ...formData, category: e.target.value })}
                required
              >
                <option value="">Select Category...</option>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>{c.name}</option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="complaint-area">District &amp; Area *</label>
              <select
                id="complaint-area"
                className="form-control"
                value={formData.location}
                onChange={(e) => setFormData({ ...formData, location: e.target.value })}
                required
              >
                <option value="">Select your area...</option>
                {[...new Set(areas.map((a) => a.city))].sort().map((district) => (
                  <optgroup key={district} label={district}>
                    {areas.filter((a) => a.city === district).map((a) => (
                      <option key={a.id} value={a.id}>{a.area}, {district}</option>
                    ))}
                  </optgroup>
                ))}
              </select>
            </div>
          </div>

          <div className="form-group">
            <label className="form-label">Address / Landmark</label>
            <input
              type="text"
              className="form-control"
              placeholder="e.g. Near the bus stand, 3rd crossing"
              value={formData.address_details}
              onChange={(e) => setFormData({ ...formData, address_details: e.target.value })}
            />
          </div>

          <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'center', marginBottom: '1.1rem', flexWrap: 'wrap' }}>
            <button type="button" className="btn btn-secondary" onClick={handleGeolocate}>
              <MapPin size={16} /> Use My Current Location
            </button>
            {coords && (
              <span className="text-success text-sm">
                <CheckCircle2 size={13} style={{ verticalAlign: 'middle' }} /> GPS captured: {coords.latitude.toFixed(5)}, {coords.longitude.toFixed(5)}
              </span>
            )}
          </div>

          <div className="form-group">
            <label className="form-label">Initial Evidence Photos (optional)</label>
            <input type="file" accept="image/*" multiple onChange={handleFileChange} className="form-control" />
            {files.length > 0 && (
              <span className="form-hint" style={{ marginTop: '0.3rem' }}>{files.length} file(s) selected</span>
            )}
          </div>

          <label className="checkbox-row">
            <input
              type="checkbox"
              checked={formData.is_public}
              onChange={(e) => setFormData({ ...formData, is_public: e.target.checked })}
            />
            Make this complaint public (visible to all citizens for community upvoting)
          </label>

          <button type="submit" className="btn btn-primary btn-block" disabled={loading}>
            {loading ? (
              <><span className="spinner spinner-sm" /> <Upload size={16} /> Submitting...</>
            ) : (
              <><FilePlus size={16} /> File Complaint</>
            )}
          </button>
        </form>
      </div>
    </div>
  );
};

export default CreateComplaint;
