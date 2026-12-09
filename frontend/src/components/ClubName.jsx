import { CLUB_PAGE, build_page_hash } from "../navigation.js";

export default function ClubName({ club, is_link }) {
  if (!is_link) {
    return <strong className="club_name">{club.name}</strong>;
  }
  return <a className="club_name" href={build_page_hash(CLUB_PAGE, club.id)}>{club.name}</a>;
}
