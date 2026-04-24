import { Route, Routes } from "react-router-dom";
import { useAuth } from "react-oidc-context";
import Dashboard from "./pages/Dashboard";
import "./style.css";

function ProtectedRoute({ children }) {
  const auth = useAuth();

  if (auth.isLoading) return <p>読み込み中...</p>;
  if (auth.error) return <p>認証エラー: {auth.error.message}</p>;

  if (!auth.isAuthenticated) {
    auth.signinRedirect();
    return <p>ログインページへ移動中...</p>;
  }

  return children;
}

export default function App() {
  return (
    <Routes>
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <Dashboard />
          </ProtectedRoute>
        }
      />
    </Routes>
  );
}
