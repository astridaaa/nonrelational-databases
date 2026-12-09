import { useState } from "react";
import { create_club } from "../api.js";
import { CLUB_PAGE, go_to_page } from "../navigation.js";
import ClubFormFields from "./ClubFormFields.jsx";

const EMPTY_CLUB = { name: "", description: "", visibility: "public" };
const IDLE_STATUS = { is_sending: false, error_message: "" };

export default function CreateClubForm() {
  const [values, set_values] = useState(EMPTY_CLUB);
  const [status, set_status] = useState(IDLE_STATUS);

  function update_value(event) {
    set_values({ ...values, [event.target.name]: event.target.value });
  }

  function handle_submit(event) {
    event.preventDefault();
    set_status({ is_sending: true, error_message: "" });
    create_club(values)
      .then((club) => go_to_page(CLUB_PAGE, club.id))
      .catch((error) => set_status({ is_sending: false, error_message: error.message }));
  }

  return (
    <form className="card_section club_form" aria-label="Create a club" onSubmit={handle_submit}>
      <h2>Create a club</h2>
      <ClubFormFields values={values} on_change={update_value} />
      <button type="submit" disabled={status.is_sending}>{status.is_sending ? "Please wait..." : "Create club"}</button>
      {status.error_message && <p className="error" role="alert">{status.error_message}</p>}
    </form>
  );
}
