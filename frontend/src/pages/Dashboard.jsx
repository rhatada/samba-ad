import { useAuth } from "react-oidc-context";
import { logout as apiLogout } from "../api";

export default function Dashboard() {
  const auth = useAuth();
  const profile = auth.user?.profile;

  async function handleLogout() {
    try {
      await apiLogout(auth.user?.access_token);
    } catch {
      // ignore
    }
    await auth.signoutRedirect();
  }

  return (
    <div className="form-container">
      <h2>ダッシュボード</h2>
      <div className="user-info">
        <p>
          ようこそ、
          <strong>
            {profile?.display_name || profile?.preferred_username}
          </strong>{" "}
          さん！
        </p>
        <p>社員番号: {profile?.employee_id || profile?.preferred_username}</p>
        {profile?.email && <p>メール: {profile.email}</p>}
      </div>
      <button onClick={handleLogout}>ログアウト</button>
    </div>
  );
}
