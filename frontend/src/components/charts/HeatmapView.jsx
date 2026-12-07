import React from 'react';
import { MapContainer, TileLayer, Marker, Popup } from 'react-leaflet';
import L from 'leaflet';

// Fix default marker icon issues with Leaflet in React
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon-2x.png',
  iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png',
});

export const HeatmapView = ({ hotspots = [], center = [17.385044, 78.486671], zoom = 12 }) => {
  return (
    <div className="map-container">
      <MapContainer center={center} zoom={zoom} scrollWheelZoom={true} style={{ height: '100%', width: '100%' }}>
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        {hotspots.filter((h) => typeof h.latitude === 'number' && typeof h.longitude === 'number').map((h) => (
          <Marker key={h.id || h.ticket_number || h.tracking_id} position={[h.latitude, h.longitude]}>
            <Popup>
              <div style={{ color: '#111827', fontFamily: 'sans-serif' }}>
                <strong style={{ fontSize: '0.9rem' }}>[{h.ticket_number || h.tracking_id}] {h.title}</strong>
                <div style={{ fontSize: '0.8rem', marginTop: '0.2rem' }}>Dept: {h.department_name || h.department || h.location_area || 'Unassigned'}</div>
                <div style={{ fontSize: '0.8rem', fontWeight: 'bold', color: h.priority === 'CRITICAL' ? '#ef4444' : '#f97316' }}>
                  Priority: {h.priority}
                </div>
                <div style={{ fontSize: '0.75rem', color: '#4b5563', marginTop: '0.2rem' }}>Status: {h.status}</div>
              </div>
            </Popup>
          </Marker>
        ))}
      </MapContainer>
    </div>
  );
};
