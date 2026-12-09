import RatingLeaderboard from "../components/RatingLeaderboard.jsx";
import TrendingGames from "../components/TrendingGames.jsx";

export default function LeaderboardPage() {
  return (
    <main className="page">
      <h1>Leaderboard</h1>
      <div className="leaderboard_layout">
        <RatingLeaderboard />
        <TrendingGames />
      </div>
    </main>
  );
}
