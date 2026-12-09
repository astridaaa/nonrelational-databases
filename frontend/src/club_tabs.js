import { list_club_invitations, list_my_clubs, list_public_clubs } from "./api.js";

export const PUBLIC_CLUBS_TAB = {
  name: "public",
  label: "Public clubs",
  load_clubs: list_public_clubs,
  empty_text: "No public clubs yet.",
  is_invitation: false,
};

export const MY_CLUBS_TAB = {
  name: "mine",
  label: "My clubs",
  load_clubs: list_my_clubs,
  empty_text: "You are not in a club yet.",
  is_invitation: false,
};

export const INVITATIONS_TAB = {
  name: "invitations",
  label: "Invitations",
  load_clubs: list_club_invitations,
  empty_text: "You have no invitations.",
  is_invitation: true,
};

export const CLUB_TABS = [PUBLIC_CLUBS_TAB, MY_CLUBS_TAB, INVITATIONS_TAB];
