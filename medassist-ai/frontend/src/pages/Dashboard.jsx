import { Link } from "react-router-dom";
import { useAuth } from "../AuthContext";

const CARDS = {
  patient: [
    ["/analytics", "Analytics Dashboard", "View your symptom trends, disease predictions, and risk summaries"],
    ["/profile", "My Profile", "View and update your personal details"],
    ["/disease-prediction", "Disease Prediction", "Predict possible disease categories from your saved symptoms"],
    ["/risk-assessment", "Risk Assessment", "Get a preliminary risk category for a saved symptom assessment"],
    ["/recommendations", "Recommendations", "View preliminary care, preventive, lifestyle, and follow-up guidance"],
    ["/health-reports", "Health Reports", "View combined health summaries and download PDF reports"],
    ["/history", "Medical History", "Record conditions, allergies, medications"],
    ["/sharing", "Share Records", "Choose which doctors/clinics can see your history"],
  ],
  doctor: [
    ["/analytics", "Analytics Dashboard", "View aggregated analytics for your authorized patients"],
    ["/profile", "My Profile", "View and update your details"],
    ["/patients", "My Patients", "Patients who have authorised you"],
  ],
  clinic: [
    ["/analytics", "Analytics Dashboard", "View aggregated analytics for your authorized patients"],
    ["/profile", "Clinic Profile", "View and update your details"],
    ["/patients", "My Patients", "Patients who have authorised you"],
  ],
  admin: [
    ["/analytics", "Analytics Dashboard", "View platform-wide health trends and system performance"],
    ["/profile", "My Profile", "View and update your details"],
    ["/admin", "Administration", "Manage users, roles and monitor the system"],
  ],
};

export default function Dashboard() {
  const { user } = useAuth();
  return (
    <div className="container">
      <div className="card">
        <h2>Welcome, {user.full_name}</h2>
        <p className="muted">Signed in as <span className="badge">{user.role}</span></p>
      </div>
      <div className="grid">
        {(CARDS[user.role] || []).map(([to, title, text]) => (
          <Link to={to} key={to} className="card">
            <h3>{title}</h3>
            <p className="muted">{text}</p>
          </Link>
        ))}
      </div>
    </div>
  );
}