import { createContext, useContext,useEffect, type ReactNode } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Navigate, Link, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { api, post, type User } from "./api";
import { Busy, ErrorBox, useAction } from "./ui";
const AuthContext = createContext<{
  user?: User;
  loading: boolean;
  reload: () => Promise<unknown>;
}>({ loading: true, reload: async () => {} });
export function AuthProvider({ children }: { children: ReactNode }) {
  const client=useQueryClient();
  const q = useQuery({
    queryKey: ["me"],
    queryFn: () => api<User>("/auth/me"),
    retry: false,
  });
  useEffect(()=>{if(!q.data)return;const timer=setInterval(()=>{post<User>('/auth/refresh').then(user=>client.setQueryData(['me'],user)).catch(()=>q.refetch());},20*60*1000);return()=>clearInterval(timer);},[q.data?.id,client]);
  return (
    <AuthContext.Provider
      value={{ user: q.data, loading: q.isPending, reload: q.refetch }}
    >
      {children}
    </AuthContext.Provider>
  );
}
export const useAuth = () => useContext(AuthContext);
export function Protected({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth();
  return loading ? (
    <Busy />
  ) : user ? (
    <>{children}</>
  ) : (
    <Navigate to="/login" replace />
  );
}
const schema = z.object({
  name: z.string().optional(),
  email: z.email("Enter a valid email address"),
  password: z.string().min(12, "Use at least 12 characters"),
});
export function AuthPage({ registering = false }: { registering?: boolean }) {
  const { reload } = useAuth();
  const navigate = useNavigate();
  const client = useQueryClient();
  const action = useAction();
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<z.infer<typeof schema>>({
    resolver: zodResolver(
      registering
        ? schema
        : schema.extend({ password: z.string().min(1, "Enter your password") }),
    ),
  });
  return (
    <main className="auth-page">
      <Link className="brand" to="/">
        ◈ KnowledgeCanvas <span>AI</span>
      </Link>
      <form
        className="panel auth-form"
        onSubmit={handleSubmit((values) =>
          action.run(async () => {
            await post(`/auth/${registering ? "register" : "login"}`, values);
            client.clear();
            await reload();
            navigate("/app");
          }),
        )}
      >
        <span className="eyebrow">YOUR CREATIVE WORKSPACE</span>
        <h1>{registering ? "Make room for your ideas." : "Welcome back."}</h1>
        <p className="muted">
          {registering
            ? "Create your private knowledge-powered studio."
            : "Continue turning knowledge into visuals."}
        </p>
        {registering && (
          <label>
            Name
            <input {...register("name")} required autoComplete="name" />
          </label>
        )}
        <label>
          Email
          <input {...register("email")} type="email" autoComplete="email" />
          {errors.email && (
            <small className="error-text">{errors.email.message}</small>
          )}
        </label>
        <label>
          Password
          <input
            {...register("password")}
            type="password"
            autoComplete={registering ? "new-password" : "current-password"}
          />
          {errors.password && (
            <small className="error-text">{errors.password.message}</small>
          )}
        </label>
        <ErrorBox error={action.error} />
        <button className="primary" disabled={action.busy}>
          {action.busy
            ? "Please wait…"
            : registering
              ? "Create account"
              : "Sign in"}
        </button>
        <p>
          {registering ? "Already have an account?" : "New here?"}{" "}
          <Link to={registering ? "/login" : "/register"}>
            {registering ? "Sign in" : "Create an account"}
          </Link>
        </p>
      </form>
    </main>
  );
}
