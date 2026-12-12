import { useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { api, message } from "./api";
import { useSession } from "./context";
import { Field } from "./UI";
export default function Auth({ register, admin }) {
  const { user, login } = useSession(),
    go = useNavigate(),
    { state } = useLocation();
  const [error, set] = useState(""),
    [busy, wait] = useState(false);
  if (user)
    return <Navigate replace to={user.role === "admin" ? "/admin" : "/"} />;
  async function submit(e) {
    e.preventDefault();
    const { name, email, password } = Object.fromEntries(
      new FormData(e.currentTarget),
    );
    wait(true);
    set("");
    try {
      if (register)
        await api.post("/auth/register", {
          name: name.trim(),
          email,
          password,
        });
      await login(email, password, !!admin);
      go(state?.from || (admin ? "/admin" : "/shop"), { replace: true });
    } catch (err) {
      set(err.isAxiosError ? message(err) : err.message);
    } finally {
      wait(false);
    }
  }
  return (
    <form
      key={admin ? "admin" : register ? "register" : "login"}
      className="panel auth"
      onSubmit={submit}
    >
      <small>{admin ? "OPERATIONS" : "CUSTOMER ACCOUNT"}</small>
      <h1>
        {register ? "Create account" : admin ? "Admin sign in" : "Welcome back"}
      </h1>
      {register && (
        <Field
          label="Full name"
          name="name"
          autoComplete="name"
          minLength={2}
          maxLength={100}
        />
      )}
      <Field label="Email" name="email" type="email" autoComplete="email" />
      <Field
        label="Password"
        name="password"
        type="password"
        autoComplete={register ? "new-password" : "current-password"}
        minLength={8}
        maxLength={128}
      />
      {error && <p role="alert">{error}</p>}
      <button disabled={busy}>
        {busy ? "Please wait…" : register ? "Create account" : "Sign in"}
      </button>
      <p>
        <Link state={state} to={register || admin ? "/login" : "/register"}>
          {register || admin ? "Customer sign in" : "Create account"}
        </Link>
      </p>
    </form>
  );
}
