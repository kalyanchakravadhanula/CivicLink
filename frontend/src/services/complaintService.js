import api from './api';

// Mirrors the backend complaint-category choices (complaints/models.py).
export const COMPLAINT_CATEGORIES = [
  { id: 'POTHOLE', name: 'Pothole & Road Damage' },
  { id: 'GARBAGE', name: 'Garbage & Waste Accumulation' },
  { id: 'DRAINAGE', name: 'Drainage & Sewage Overflow' },
  { id: 'STREETLIGHT', name: 'Streetlight Failure & Electrical' },
  { id: 'WATER_SUPPLY', name: 'Water Supply Leakage / Shortage' },
  { id: 'PUBLIC_HEALTH', name: 'Public Health & Sanitation' },
  { id: 'PARK_MAINTENANCE', name: 'Parks & Infrastructure' },
  { id: 'OTHER', name: 'Other Municipal Issues' }
];

// All paths verified against backend/civiclink_backend/urls.py and the
// ComplaintViewSet actions (complaints/views.py).
export const complaintService = {
  getDepartments: async () => {
    const res = await api.get('/departments/');
    return res.data.results || res.data;
  },

  getCategories: async () => COMPLAINT_CATEGORIES,

  getAreas: async () => (await api.get('/locations/')).data,

  sendDirective: async (complaintId, message) =>
    (await api.post(`/complaints/${complaintId}/directive/`, { message })).data,

  getOverview: async () => (await api.get('/analytics/overview/')).data,

  // params: { view_type: 'all' | 'mine' | 'public', search, ordering, page }
  getComplaints: async (params = {}) => {
    const res = await api.get('/complaints/', { params: { page_size: 200, ...params } });
    return res.data;
  },

  getComplaintById: async (id) => {
    const res = await api.get(`/complaints/${id}/`);
    return res.data;
  },

  createComplaint: async (payload) => {
    const res = await api.post('/complaints/', payload);
    return res.data;
  },

  // Complainant edit before assignment (safe fields only).
  editComplaint: async (id, payload) => {
    const res = await api.patch(`/complaints/${id}/edit/`, payload);
    return res.data;
  },

  // Staff actions (role-scoped and state-machine validated server-side)
  assignOfficer: async (complaintId, officerId) => {
    const res = await api.post(`/complaints/${complaintId}/assign/`, { officer_id: officerId });
    return res.data;
  },

  assignFieldEmployee: async (complaintId, fieldEmployeeId) => {
    const res = await api.post(`/complaints/${complaintId}/assign/`, { field_employee_id: fieldEmployeeId });
    return res.data;
  },

  acceptComplaint: async (complaintId) => {
    const res = await api.post(`/complaints/${complaintId}/update_status/`, {
      status: 'IN_PROGRESS',
      remarks: 'Assignment accepted; work started.'
    });
    return res.data;
  },

  rejectComplaint: async (complaintId, rejectionReason) => {
    const res = await api.post(`/complaints/${complaintId}/update_status/`, {
      status: 'REJECTED',
      remarks: rejectionReason
    });
    return res.data;
  },

  updateStatus: async (complaintId, status, remarks = '') => {
    const res = await api.post(`/complaints/${complaintId}/update_status/`, { status, remarks });
    return res.data;
  },

  // Upload resolution proof images (evidence_type=RESOLUTION) one by one.
  uploadResolutionProof: async (complaintId, files) => {
    for (const file of files) {
      const data = new FormData();
      data.append('image', file);
      data.append('evidence_type', 'RESOLUTION');
      await api.post(`/complaints/${complaintId}/upload_evidence/`, data, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
    }
  },

  uploadEvidence: async (complaintId, file, evidenceType = 'FIELD_PROGRESS') => {
    const data = new FormData();
    data.append('image', file);
    data.append('evidence_type', evidenceType);
    const res = await api.post(`/complaints/${complaintId}/upload_evidence/`, data, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
    return res.data;
  },

  resolveComplaint: async (complaintId, resolutionNotes = '') => {
    const res = await api.post(`/complaints/${complaintId}/update_status/`, {
      status: 'RESOLVED',
      remarks: resolutionNotes || 'Work completed and verified on site.'
    });
    return res.data;
  },

  // Citizen reopen appeal (requires >= 15 char justification server-side).
  reopenComplaint: async (complaintId, justification) => {
    const res = await api.post(`/complaints/${complaintId}/update_status/`, {
      status: 'REOPENED',
      remarks: justification
    });
    return res.data;
  },

  toggleUpvote: async (complaintId) => {
    const res = await api.post(`/complaints/${complaintId}/vote/`);
    return res.data;
  },

  checkDuplicates: async (title, description) => {
    const res = await api.post('/complaints/check_duplicates/', { title, description });
    return res.data.duplicates || [];
  },

  // Feedback (rating + confirmation) closes RESOLVED complaints server-side.
  submitFeedback: async (complaintId, rating, comments, isSatisfied = true) => {
    const res = await api.post('/feedback/', {
      complaint: complaintId, rating, comments, is_satisfied: isSatisfied
    });
    return res.data;
  },

  // Analytics (Authority role)
  getAuthorityDashboard: async () => {
    const res = await api.get('/analytics/authority-dashboard/');
    return res.data;
  },

  getCityPulse: async () => {
    const res = await api.get('/analytics/city-pulse/');
    return res.data;
  },

  getTrends: async (days = 14) => {
    const res = await api.get(`/analytics/trends/?days=${days}`);
    return res.data;
  },

  getHotspots: async () => {
    const res = await api.get('/analytics/hotspots/');
    return res.data;
  },

  // CSV export is fetched WITH the Authorization header and downloaded as a
  // blob (a bare window.open would lose the JWT and fail).
  exportReport: async (format = 'csv') => {
    const res = await api.get(`/analytics/export/?format=${format}`, {
      responseType: 'blob'
    });
    const url = window.URL.createObjectURL(new Blob([res.data]));
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', `civiclink_report.${format}`);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  }
};
