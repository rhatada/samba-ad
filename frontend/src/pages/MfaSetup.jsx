import { useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { confirmMfaSetup, getMe, setupMfa } from "../api";
import { useAuth } from "../context/AuthContext";

export default function MfaSetup() {
  const [qrCode, setQrCode] = useState("");
  const [secret, setSecret] = useState("");
  const [code, setCode] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const { loginUser } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const setupToken = location.state?.setupToken;

  useEffect(() => {
    if (!setupToken) {
      navigate("/login");
      return;
    }
    setupMfa(setupToken)
      .then((data) => {
        setQrCode(data.qr_code);
        setSecret(data.secret);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [setupToken, navigate]);

  async function handleConfirm(e) {
    e.preventDefault();
    setError("");
    try {
      await confirmMfaSetup(setupToken, code);
      const user = await getMe();
      loginUser(user);
      navigate("/");
    } catch (err) {
      setError(err.message);
    }
  }

  if (loading) {
    return (
      <div className="form-container">
        <p>読み込み中...</p>
      </div>
    );
  }

  return (
    <div className="form-container">
      <h2>二要素認証の設定</h2>
      {error && <p className="error">{error}</p>}
      <div className="mfa-setup">
        <p className="mfa-instruction">
          認証アプリ（Google Authenticator等）で下のQRコードを読み取ってください。
        </p>
        {qrCode && (
          <div className="qr-container">
            <img src={`data:image/png;base64,${qrCode}`} alt="QRコード" />
          </div>
        )}
        <details className="secret-details">
          <summary>手動で入力する場合</summary>
          <code className="secret-code">{secret}</code>
        </details>
        <form onSubmit={handleConfirm}>
          <input
            type="text"
            inputMode="numeric"
            autoComplete="one-time-code"
            placeholder="認証コード（6桁）"
            value={code}
            onChange={(e) => setCode(e.target.value)}
            maxLength={6}
            required
          />
          <button type="submit">設定を完了</button>
        </form>
      </div>
    </div>
  );
}
