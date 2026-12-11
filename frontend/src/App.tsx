import { Navigate, Route, Routes } from "react-router";

import { Layout } from "./components/Layout";
import { RequireAuth } from "./components/RequireAuth";
import { AuthPage } from "./pages/AuthPage";
import { DebateRoom } from "./pages/DebateRoom";
import { DebateSetup } from "./pages/DebateSetup";
import { History } from "./pages/History";
import { Home } from "./pages/Home";
import { Practice } from "./pages/Practice";
import { SessionPage } from "./pages/SessionPage";

export function App() {
  return (
    <Routes>
      <Route path="/login" element={<AuthPage mode="login" />} />
      <Route path="/register" element={<AuthPage mode="register" />} />
      <Route
        element={
          <RequireAuth>
            <Layout />
          </RequireAuth>
        }
      >
        <Route index element={<Home />} />
        <Route path="practice" element={<Practice />} />
        <Route path="sessions/:id" element={<SessionPage />} />
        <Route path="debate" element={<DebateSetup />} />
        <Route path="debate/:id" element={<DebateRoom />} />
        <Route path="history" element={<History />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
