import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { getMe, login, verifyMfa } from "../api";
import { useAuth } from "../context/AuthContext";

export default function Login() {
  const [employeeId, setEmployeeId] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [step, setStep] = useState("login");
  const [mfaToken, setMfaToken] = useState("");
  const [mfaCode, setMfaCode] = useState("");
  const { loginUser } = useAuth();
  const navigate = useNavigate();

  async function handleLogin(e) {
    e.preventDefault();
    setError("");
    try {
      const result = await login(employeeId, password);
      if (result.status === "mfa_required") {
        setMfaToken(result.mfa_token);
        setStep("mfa");
      } else if (result.status === "mfa_setup_required") {
        navigate("/mfa-setup", { state: { setupToken: result.setup_token } });
      } else {
        const user = await getMe();
        loginUser(user);
        navigate("/");
      }
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleMfaVerify(e) {
    e.preventDefault();
    setError("");
    try {
      await verifyMfa(mfaToken, mfaCode);
      const user = await getMe();
      loginUser(user);
      navigate("/");
    } catch (err) {
      setError(err.message);
    }
  }

  if (step === "mfa") {
    return (
      <div className="form-container">
        <h2>二要素認証</h2>
        {error && <p className="error">{error}</p>}
        <p className="mfa-instruction">
          認証アプリに表示されている6桁のコードを入力してください。
        </p>
        <form onSubmit={handleMfaVerify}>
          <input
            type="text"
            inputMode="numeric"
            autoComplete="one-time-code"
            placeholder="認証コード（6桁）"
            value={mfaCode}
            onChange={(e) => setMfaCode(e.target.value)}
            maxLength={6}
            required
          />
          <button type="submit">認証</button>
        </form>
      </div>
    );
  }

  return (
    <div className="form-container">
      <h2>ログイン</h2>
      {error && <p className="error">{error}</p>}
      <form onSubmit={handleLogin}>
        <input
          type="text"
          placeholder="社員番号"
          value={employeeId}
          onChange={(e) => setEmployeeId(e.target.value)}
          required
        />
        <input
          type="password"
          placeholder="パスワード"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
        />
        <button type="submit">ログイン</button>
      </form>
    </div>
  );
}
