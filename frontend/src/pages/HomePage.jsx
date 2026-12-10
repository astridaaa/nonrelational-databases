import AnalysisBoard from "../components/AnalysisBoard.jsx";

export default function HomePage({ current_user }) {
  return (
    <main className="page analysis_page">
      <h1>Welcome, {current_user.display_name}</h1>
      <AnalysisBoard />
    </main>
  );
}
