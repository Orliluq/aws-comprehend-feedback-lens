
"use client";

import {
  useEffect,
  useState,
  type FormEvent,
  type ReactNode,
} from "react";

import {
  confirmResetPassword,
  confirmSignIn,
  fetchAuthSession,
  getCurrentUser,
  resetPassword,
  signIn,
  signOut,
} from "aws-amplify/auth";

import { isAuthConfigured } from "@/lib/amplify";

type AuthView = "sign-in" | "new-password" | "reset-password";
type AuthStatus = "checking" | "anonymous" | "authenticated" | "unconfigured";

interface AuthGateProps {
  children: ReactNode;
}

export function AuthGate({ children }: AuthGateProps) {
  const [status, setStatus] = useState<AuthStatus>(
    isAuthConfigured ? "checking" : "unconfigured"
  );

  const [view, setView] = useState<AuthView>("sign-in");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [code, setCode] = useState("");

  const [userEmail, setUserEmail] = useState("");
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!isAuthConfigured) return;

    let active = true;

    async function restoreSession() {
      try {
        const session = await fetchAuthSession();

        if (!session.tokens?.accessToken) {
          throw new Error("No active session");
        }

        const user = await getCurrentUser();

        if (active) {
          setUserEmail(user.username);
          setStatus("authenticated");
        }
      } catch {
        if (active) {
          setStatus("anonymous");
        }
      }
    }

    void restoreSession();

    return () => {
      active = false;
    };
  }, []);

  function clearMessages() {
    setError("");
    setMessage("");
  }

  async function completeAuthentication() {
    const session = await fetchAuthSession();

    if (!session.tokens?.accessToken) {
      throw new Error("No se pudo establecer una sesión válida.");
    }

    const user = await getCurrentUser();

    setUserEmail(user.username);
    setStatus("authenticated");
    setPassword("");
    setNewPassword("");
    setCode("");
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    clearMessages();
    setBusy(true);

    const username = email.trim().toLowerCase();

    try {
      if (view === "sign-in") {
        const result = await signIn({
          username,
          password,
        });

        switch (result.nextStep.signInStep) {
          case "DONE":
            await completeAuthentication();
            break;

          case "CONFIRM_SIGN_IN_WITH_NEW_PASSWORD_REQUIRED":
            setView("new-password");
            setMessage(
              "Debes establecer una contraseña nueva para continuar."
            );
            break;

          case "RESET_PASSWORD":
            setView("reset-password");
            setMessage(
              "Debes restablecer tu contraseña antes de continuar."
            );
            break;

          default:
            throw new Error(
              "Se requiere un paso adicional de autenticación no configurado."
            );
        }
      }

      if (view === "new-password") {
        await confirmSignIn({
          challengeResponse: newPassword,
        });

        await completeAuthentication();
      }

      if (view === "reset-password") {
        await confirmResetPassword({
          username,
          confirmationCode: code.trim(),
          newPassword,
        });

        setView("sign-in");
        setPassword("");
        setNewPassword("");
        setCode("");

        setMessage(
          "Contraseña actualizada. Ya puedes iniciar sesión."
        );
      }
    } catch (caught) {
      setError(
        caught instanceof Error
          ? caught.message
          : "No se pudo completar la autenticación."
      );
    } finally {
      setBusy(false);
    }
  }

  async function handlePasswordReset() {
    clearMessages();

    if (!email.trim()) {
      setError("Introduce tu correo electrónico primero.");
      return;
    }

    setBusy(true);

    try {
      const result = await resetPassword({
        username: email.trim().toLowerCase(),
      });

      if (
        result.nextStep.resetPasswordStep ===
        "CONFIRM_RESET_PASSWORD_WITH_CODE"
      ) {
        setView("reset-password");
        setMessage(
          "Hemos solicitado un código de recuperación para tu correo."
        );
      } else {
        setMessage("Sigue las instrucciones de recuperación de contraseña.");
      }
    } catch (caught) {
      setError(
        caught instanceof Error
          ? caught.message
          : "No se pudo iniciar la recuperación."
      );
    } finally {
      setBusy(false);
    }
  }

  async function handleSignOut() {
    try {
      await signOut();
      setUserEmail("");
      setPassword("");
      setView("sign-in");
      clearMessages();
      setStatus("anonymous");
    } catch {
      setError("No se pudo cerrar la sesión correctamente.");
    }
  }

  if (status === "authenticated") {
    return (
      <>
        <div className="auth-session-bar">
          <span>
            Sesión iniciada como <strong>{userEmail}</strong>
          </span>

          <button
            id="button"
            name="button"
            type="button"
            className="auth-session-button"
            onClick={handleSignOut}
          >
            Cerrar sesión
          </button>
        </div>

        {children}
      </>
    );
  }

  return (
    <main className="auth-shell">
      <section className="auth-card">
        <div className="auth-brand">
          <span className="brand__mark" aria-hidden="true">
            <span />
            <span />
            <span />
          </span>
          <span>
            feedback<span className="brand__light">lens</span>
          </span>
        </div>

        <span className="auth-eyebrow">PRIVATE ACCESS · AMAZON COGNITO</span>

        <h1>
          {status === "checking"
            ? "Verificando sesión"
            : status === "unconfigured"
              ? "Configuración pendiente"
              : view === "new-password"
                ? "Crea tu contraseña"
                : view === "reset-password"
                  ? "Restablece tu contraseña"
                  : "Bienvenido de nuevo"}
        </h1>

        <p className="auth-description">
          {status === "checking"
            ? "Estamos comprobando tus credenciales."
            : status === "unconfigured"
              ? "Configura las variables de Amazon Cognito para habilitar el acceso."
              : view === "new-password"
                ? "Tu contraseña temporal debe reemplazarse por una nueva."
                : view === "reset-password"
                  ? "Introduce el código que recibiste por correo."
                  : "Inicia sesión para acceder al análisis de comentarios."}
        </p>

        {status === "unconfigured" ? (
          <div className="auth-notice">
            <strong>Variables pendientes:</strong>
            <code>NEXT_PUBLIC_COGNITO_USER_POOL_ID</code>
            <code>NEXT_PUBLIC_COGNITO_USER_POOL_CLIENT_ID</code>
          </div>
        ) : status === "checking" ? (
          <div className="auth-loading">
            <span className="loading-spinner" />
            <span>Comprobando...</span>
          </div>
        ) : (
          <form className="auth-form" onSubmit={handleSubmit}>
            <label className="auth-field">
              Correo electrónico
              <input
                id="email"
                name="email"
                type="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                placeholder="tu@correo.com"
                autoComplete="username"
                required
                disabled={busy || view === "new-password"}
              />
            </label>

            {view === "sign-in" && (
              <label className="auth-field">
                Contraseña
                <input
                  id="password"
                  name="password"
                  type="password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  autoComplete="current-password"
                  required
                  disabled={busy}
                />
              </label>
            )}

            {view === "reset-password" && (
              <label className="auth-field">
                Código de verificación
                <input
                  id="text"
                  name="text"
                  type="text"
                  value={code}
                  onChange={(event) => setCode(event.target.value)}
                  autoComplete="one-time-code"
                  required
                  disabled={busy}
                />
              </label>
            )}

            {view !== "sign-in" && (
              <label className="auth-field">
                {view === "new-password"
                  ? "Nueva contraseña"
                  : "Nueva contraseña"}
                <input
                  id="password"
                  name="password"
                  type="password"
                  value={newPassword}
                  onChange={(event) =>
                    setNewPassword(event.target.value)
                  }
                  autoComplete="new-password"
                  minLength={12}
                  required
                  disabled={busy}
                />
              </label>
            )}

            {error && (
              <p className="auth-error" role="alert">
                {error}
              </p>
            )}

            {message && (
              <p className="auth-message" role="status">
                {message}
              </p>
            )}

            <button
              id="submit"
              name="submit"
              type="submit"
              className="button button--primary auth-submit"
              disabled={busy}
            >
              {busy
                ? "Procesando..."
                : view === "sign-in"
                  ? "Iniciar sesión"
                  : view === "new-password"
                    ? "Guardar contraseña"
                    : "Restablecer contraseña"}
            </button>

            {view === "sign-in" && (
              <button
                id="button"
                name="button"
                type="button"
                className="auth-link"
                onClick={handlePasswordReset}
                disabled={busy}
              >
                ¿Olvidaste tu contraseña?
              </button>
            )}

            {view !== "sign-in" && (
              <button
                id="button"
                name="button"
                type="button"
                className="auth-link"
                onClick={() => {
                  setView("sign-in");
                  clearMessages();
                }}
                disabled={busy}
              >
                Volver al inicio de sesión
              </button>
            )}
          </form>
        )}

        <p className="auth-footer">
          Acceso privado · Powered by Amazon Cognito
        </p>
      </section>
    </main>
  );
}
