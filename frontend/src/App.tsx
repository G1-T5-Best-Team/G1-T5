/**
 * App.tsx
 *
 * Purpose:
 * 1. Provides the application's root shell.
 * 2. Displays a top bar with the application title and meeting selector.
 * 3. Configures routing between Dashboard and Chat pages.
 *
 * Exports:
 * 1. App - Root application component.
 *
 * Owner: OMARSALMAN1510
 */

import { BrowserRouter, NavLink, Route, Routes } from "react-router-dom";
import { DashboardPage } from "./pages/DashboardPage";
import { ChatPage } from "./pages/ChatPage";
import "./App.css";

/**
 * Root application shell.
 *
 * @returns Application layout.
 */
function App() {
  return (
    <BrowserRouter>
      <div className="app">
        <header className="top-bar">
          <div className="brand">
            <div className="brand-icon">🧠</div>

            <div className="brand-info">
              <h1>Meeting Intelligence</h1>
              <p>AI Meeting Analytics Platform</p>
            </div>
          </div>

          <div className="top-actions">
            <select
              className="meeting-selector"
              defaultValue=""
              aria-label="Meeting Selector"
            >
              <option value="" disabled>
                Select Meeting
              </option>

              <option value="placeholder">No meetings available</option>
            </select>
          </div>
        </header>

        <nav className="navigation">
          <NavLink
            to="/"
            end
            className={({ isActive }) =>
              isActive ? "nav-link active" : "nav-link"
            }
          >
            📊 Dashboard
          </NavLink>

          <NavLink
            to="/chat"
            className={({ isActive }) =>
              isActive ? "nav-link active" : "nav-link"
            }
          >
            💬 Chat
          </NavLink>
        </nav>

        <main className="page-content">
          <Routes>
            <Route path="/" element={<DashboardPage />} />
            <Route path="/chat" element={<ChatPage />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}

export default App;