import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router";

import { api } from "../api/client";
import type { SessionDetail } from "../api/types";
import { FeedbackView } from "../components/FeedbackView";
import { Alert, PageHeader, Spinner } from "../components/ui";
import { dateTime } from "../lib/format";

export function SessionPage() {
  const { id = "" } = useParams();
  const navigate = useNavigate();
  const [session, setSession] = useState<SessionDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [confirming, setConfirming] = useState(false);

  useEffect(() => {
    let cancelled = false;
    api
      .session(id)
      .then((s) => !cancelled && setSession(s))
      .catch((err: Error) => !cancelled && setError(err.message));
    return () => {
      cancelled = true;
    };
  }, [id]);

  async function remove() {
    try {
      await api.deleteSession(id);
      navigate("/history", { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Couldn't delete this session");
    }
  }

  if (error) return <Alert>{error}</Alert>;
  if (!session) return <Spinner />;

  return (
    <div>
      <Link to="/history" className="text-sm text-accent">
        ← History
      </Link>
      <PageHeader
        title={session.topic || "Untitled speech"}
        subtitle={`${dateTime(session.created_at)} · ${session.mode === "debate" ? "Debate turn" : "Practice"} · ${session.input_mode}`}
        actions={
          confirming ? (
            <>
              <button type="button" className="btn-secondary" onClick={() => setConfirming(false)}>
                Keep
              </button>
              <button type="button" className="btn bg-bad text-white hover:opacity-90" onClick={() => void remove()}>
                Delete permanently
              </button>
            </>
          ) : (
            <button type="button" className="btn-ghost" onClick={() => setConfirming(true)}>
              Delete
            </button>
          )
        }
      />
      {session.feedback ? (
        <FeedbackView feedback={session.feedback} />
      ) : (
        <Alert tone="info">No feedback was stored for this session.</Alert>
      )}
    </div>
  );
}
