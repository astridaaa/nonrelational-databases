from app.models.common import PageSettings
from app.services import sample_data


def list_friends(user: dict, page_settings: PageSettings) -> dict:
    friend = sample_data.build_sample_short_user(sample_data.SAMPLE_FRIEND_ID, "nika")
    friend["since"] = sample_data.SAMPLE_TIME
    return sample_data.build_page([friend], page_settings)


def remove_friend(user: dict, friend_id: str) -> dict:
    return {"message": "Friend removed"}


def list_friend_requests(user: dict) -> dict:
    incoming_user = sample_data.build_sample_short_user(sample_data.SAMPLE_OTHER_USER_ID, "jonas")
    return {"incoming": [incoming_user], "outgoing": []}


def send_friend_request(user: dict, target_user_id: str) -> dict:
    return {"message": "Friend request sent"}


def accept_friend_request(user: dict, requester_id: str) -> dict:
    return {"message": "Friend request accepted"}


def decline_friend_request(user: dict, requester_id: str) -> dict:
    return {"message": "Friend request declined"}


def get_friend_suggestions(user: dict) -> dict:
    suggestion = {"user_id": sample_data.SAMPLE_OTHER_USER_ID, "username": "jonas", "mutual_friends": 2}
    return {"items": [suggestion]}


def get_mutual_friends(user: dict, other_user_id: str) -> dict:
    mutual_friend = sample_data.build_sample_short_user(sample_data.SAMPLE_FRIEND_ID, "nika")
    return {"user_id": other_user_id, "count": 1, "items": [mutual_friend]}
