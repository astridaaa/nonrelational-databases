import { useEffect, useState } from "react";
import { get_club } from "../api.js";
import ClubDetails from "../components/ClubDetails.jsx";
import PageMessage from "../components/PageMessage.jsx";
import { load_while_shown } from "../loading.js";

const NOT_FOUND_STATUS = 404;

function load_club(parameter, set_club, set_error) {
  if (!parameter) {
    return undefined;
  }
  const show_club = (club) => {
    set_error(null);
    set_club(club);
  };
  return load_while_shown(() => get_club(parameter), show_club, set_error);
}

function choose_message(parameter, error, club) {
  if (!parameter || (error && error.status === NOT_FOUND_STATUS)) {
    return <PageMessage text="Club not found" is_error><a href="#/clubs">Back to the clubs</a></PageMessage>;
  }
  if (error) {
    return <PageMessage text={error.message} is_error />;
  }
  if (club === null) {
    return <PageMessage text="Loading..." />;
  }
  return null;
}

export default function ClubPage({ parameter, current_user }) {
  const [club, set_club] = useState(null);
  const [error, set_error] = useState(null);
  const [refresh_count, set_refresh_count] = useState(0);
  const on_changed = () => set_refresh_count((count) => count + 1);
  const message = choose_message(parameter, error, club);

  useEffect(() => load_club(parameter, set_club, set_error), [parameter, refresh_count]);

  if (message) {
    return message;
  }
  return <ClubDetails club={club} my_id={current_user.id} refresh_count={refresh_count} on_changed={on_changed} />;
}
