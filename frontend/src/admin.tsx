import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { api, patch, type Collection } from "./api";
import { useAuth } from "./auth";
import { Badge, Busy, Empty, ErrorBox, Title, useAction } from "./ui";
import { ProviderStatus } from "./pages";
export function AdminPanel() {
  const { user } = useAuth();
  const [page, setPage] = useState(1);
  const action = useAction();
  const client = useQueryClient();
  const enabled = user?.role === "admin";
  const overview = useQuery({
    queryKey: ["admin"],
    queryFn: () => api("/admin/overview"),
    enabled,
    refetchInterval: 10000,
  });
  const users = useQuery({
    queryKey: ["admin-users", page],
    queryFn: () =>
      api<Collection<any>>(`/admin/users?page=${page}&page_size=20`),
    enabled,
  });
  const jobs = useQuery({
    queryKey: ["admin-jobs"],
    queryFn: () => api<Collection<any>>("/admin/jobs"),
    enabled,
    refetchInterval: 5000,
  });
  if (!enabled) return <Empty>Administrator access is required.</Empty>;
  const counts = ["users", "documents", "generations", "images"].map(
    (name) => ({ name, count: overview.data?.[name] ?? 0 }),
  );
  return (
    <>
      <Title eyebrow="SYSTEM OPERATIONS" title="Administration" />
      <ErrorBox
        error={overview.error || users.error || jobs.error || action.error}
      />
      {overview.isPending ? (
        <Busy />
      ) : (
        <>
          <div className="stat-grid">
            {counts.map((x) => (
              <div className="panel stat" key={x.name}>
                <span>{x.name}</span>
                <strong>{x.count}</strong>
              </div>
            ))}
          </div>
          <div className="split">
            <div className="panel">
              <h2>Persisted resource counts</h2>
              <ResponsiveContainer width="100%" height={210}>
                <BarChart data={counts}>
                  <XAxis dataKey="name" stroke="#a09bad" />
                  <YAxis allowDecimals={false} stroke="#a09bad" />
                  <Tooltip />
                  <Bar dataKey="count" fill="#9c7ae9" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
              <p className="muted">
                Storage:{" "}
                {((overview.data?.storage_bytes || 0) / 1024 / 1024).toFixed(2)}{" "}
                MiB · Failed generation jobs: {overview.data?.failed_jobs ?? 0}{" "}
                · Pending storage deletions:{" "}
                {overview.data?.pending_storage_deletions ?? 0}
              </p>
            </div>
            <div className="panel">
              <h2>Provider configuration</h2>
              <ProviderStatus />
            </div>
          </div>
        </>
      )}
      <section className="panel section-gap">
        <h2>User access</h2>
        <p className="muted">
          Disabling an account revokes its sessions. Administrator accounts are
          protected. Roles are promoted through the server management command.
        </p>
        {users.data?.items.map((u) => (
          <div className="document-row" key={u.id}>
            <div>
              <strong>{u.name}</strong>
              <p>{u.email}</p>
            </div>
            <Badge>{u.role}</Badge>
            <button
              disabled={action.busy || u.role === "admin"}
              onClick={() => {
                if (
                  confirm(
                    `${u.is_active ? "Disable" : "Enable"} access for ${u.email}?`,
                  )
                )
                  action.run(async () => {
                    await patch(`/admin/users/${u.id}`, {
                      is_active: !u.is_active,
                    });
                    await client.invalidateQueries({
                      queryKey: ["admin-users"],
                    });
                  });
              }}
            >
              {u.is_active ? "Disable account" : "Enable account"}
            </button>
          </div>
        ))}
        <nav className="pagination">
          <button disabled={page === 1} onClick={() => setPage((p) => p - 1)}>
            Previous
          </button>
          <span>Page {page}</span>
          <button
            disabled={!users.data || page * 20 >= users.data.total}
            onClick={() => setPage((p) => p + 1)}
          >
            Next
          </button>
        </nav>
      </section>
      <section className="panel section-gap">
        <h2>Generation jobs</h2>
        {jobs.data?.items.length ? (
          jobs.data.items.map((job) => (
            <div className="document-row" key={job.id}>
              <div>
                <strong>{job.id}</strong>
                <p className="muted">
                  {job.selected_provider} · {job.model_name}
                </p>
              </div>
              <Badge>{job.status}</Badge>
              {job.error_message && <small>{job.error_message}</small>}
            </div>
          ))
        ) : (
          <Empty>No generation jobs.</Empty>
        )}
      </section>
      <section className="panel section-gap">
        <h2>Recent audit events</h2>
        {overview.data?.audit_events?.map((event: any) => (
          <div className="document-row" key={event.id}>
            <strong>{event.event_type}</strong>
            <small>{new Date(event.created_at).toLocaleString()}</small>
            <small>{event.resource_id || "—"}</small>
          </div>
        ))}
      </section>
    </>
  );
}
