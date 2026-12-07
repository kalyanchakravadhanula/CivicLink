// Single shared axios instance for the whole app (lives in src/api/client.js).
// All services MUST use this client so auth headers, token refresh and logout
// behaviour stay consistent across the application.
export { default } from '../api/client';
