/**
 * client.ts — typed fetch wrappers for the backend API (plan.md §2.5).
 *
 * Purpose: the ONLY file that calls fetch. One function per endpoint, typed
 * with src/api/types.ts. Throws typed errors; pages render error/loading
 * states. API base URL comes from import.meta.env — never hardcoded.
 *
 * Exports (planned): uploadMeeting, listMeetings, getMeeting, getDashboard, sendChat.
 * Consumes: types.ts. Used by: pages and upload/chat components.
 * Owner: OMARSALMAN1510
 */

export {};
