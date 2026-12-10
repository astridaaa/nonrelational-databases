import ActivityChart from "../components/ActivityChart.jsx";
import CommunityAverages from "../components/CommunityAverages.jsx";
import GameLengthChart from "../components/GameLengthChart.jsx";
import GroupActivityChart from "../components/GroupActivityChart.jsx";
import OpeningAccuracyChart from "../components/OpeningAccuracyChart.jsx";
import PlayerLookup from "../components/PlayerLookup.jsx";

export default function ReportsPage() {
  return (
    <main className="page reports_page">
      <h1>Reports</h1>
      <PlayerLookup />
      <ActivityChart />
      <CommunityAverages />
      <GroupActivityChart />
      <GameLengthChart />
      <OpeningAccuracyChart />
    </main>
  );
}
