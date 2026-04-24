import { useAuth } from "../context/AuthContext";

export default function Dashboard() {
  const { user, logout } = useAuth();

  return (
    <div className="form-container">
      <h2>ダッシュボード</h2>
      <div className="user-info">
        <p>
          ようこそ、<strong>{user.display_name || user.employee_id}</strong>{" "}
          さん！
        </p>
        <p>社員番号: {user.employee_id}</p>
        {user.email && <p>メール: {user.email}</p>}
      </div>
      <button onClick={logout}>ログアウト</button>
    </div>
  );
}
