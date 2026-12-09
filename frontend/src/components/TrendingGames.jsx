import { useEffect, useState } from "react";
import { list_trending_games } from "../api.js";
import { format_count } from "../formatting.js";
import { load_into_state } from "../loading.js";
import CardSection from "./CardSection.jsx";
import GameRow from "./GameRow.jsx";
import ItemList from "./ItemList.jsx";

export default function TrendingGames() {
  const [trending, set_trending] = useState(null);
  const [error_message, set_error_message] = useState("");
  const title = trending ? `Trending today, ${trending.date}` : "Trending today";

  useEffect(() => load_into_state(list_trending_games, set_trending, set_error_message), []);

  return (
    <CardSection title={title} error_message={error_message}>
      {!error_message && (
        <ItemList items={trending && trending.items} empty_text="No games have been viewed today.">
          {trending && trending.items.map((item) => (
            <GameRow key={item.game.id} game={item.game} extra={format_count(item.views_today, "view today", "views today")} />
          ))}
        </ItemList>
      )}
    </CardSection>
  );
}
