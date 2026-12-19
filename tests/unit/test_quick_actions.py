from pathlib import Path
from unittest.mock import patch

import pytest
from streamlit.testing.v1 import AppTest

USER = {"id": 1, "email": "user@example.com", "role": "user"}
ANALYTICS = {
    "total": 0,
    "resolved": 0,
    "pending": 0,
    "weekly": [{"week": "2026-12-14", "created": 0, "resolved": 0}],
}

PROJECT_ROOT = Path(__file__).resolve().parents[2]
APP_PATH = PROJECT_ROOT / "frontend" / "app.py"


def test_frontend_sign_in_starts_an_authenticated_session() -> None:
    with patch(
        "frontend.api_client.login",
        return_value={"access_token": "test-token"},
    ), patch(
        "frontend.api_client.current_user",
        return_value=USER,
    ), patch(
        "frontend.api_client.health",
        return_value={"assistant": {"name": "Thara", "ready": True}},
    ), patch(
        "frontend.api_client.analytics",
        return_value=ANALYTICS,
    ), patch("frontend.api_client.list_tickets", return_value=[]):
        app = AppTest.from_file(str(APP_PATH), default_timeout=10).run()
        app.text_input(key="login_email").set_value("user@example.com")
        app.text_input(key="login_password").set_value("correct-password")
        next(button for button in app.button if button.label == "Sign in").click()
        app.run()

    assert app.session_state["access_token"] == "test-token"
    assert app.session_state["current_user"]["role"] == "user"
    assert not app.exception


@pytest.mark.parametrize(
    ("label", "destination"),
    [
        ("💬 Ask AI Assistant", "AI Assistant"),
        ("🎟 Create Ticket", "Create Ticket"),
        ("📖 Browse KB", "Knowledge Base"),
        ("📊 View Analytics", "Analytics"),
    ],
)
def test_quick_actions_navigate_to_their_pages(
    label: str, destination: str
) -> None:
    with patch(
        "frontend.api_client.current_user",
        return_value=USER,
    ), patch(
        "frontend.api_client.health",
        return_value={"assistant": {"name": "Thara", "ready": True}},
    ), patch(
        "frontend.api_client.analytics",
        return_value=ANALYTICS,
    ), patch("frontend.api_client.list_tickets", return_value=[]):
        app = AppTest.from_file(str(APP_PATH), default_timeout=10)
        app.session_state["access_token"] = "test-token"
        app.run()
        next(button for button in app.button if button.label == label).click()
        app.run()

    assert app.session_state["active_page"] == destination
    assert not app.exception


def test_create_ticket_action_submits_a_ticket() -> None:
    with patch(
        "frontend.api_client.current_user",
        return_value=USER,
    ), patch(
        "frontend.api_client.health",
        return_value={"assistant": {"name": "Thara", "ready": True}},
    ), patch(
        "frontend.api_client.analytics",
        return_value=ANALYTICS,
    ), patch(
        "frontend.api_client.list_tickets",
        side_effect=[
            [],
            [
                {
                    "id": 1048,
                    "subject": "VPN disconnects",
                    "description": "The VPN disconnects every few minutes.",
                    "priority": "normal",
                    "status": "open",
                }
            ],
        ],
    ), patch(
        "frontend.api_client.create_ticket",
        return_value={"id": 1048},
    ):
        app = AppTest.from_file(str(APP_PATH), default_timeout=10)
        app.session_state["access_token"] = "test-token"
        app.run()
        next(
            button for button in app.button if button.label == "🎟 Create Ticket"
        ).click()
        app.run()
        app.text_input(key="ticket_subject").set_value("VPN disconnects")
        app.text_area(key="ticket_description").set_value(
            "The VPN disconnects every few minutes."
        )
        next(
            button for button in app.button if button.label == "Submit Ticket"
        ).click()
        app.run()
        assert any("Ticket #TKT-1048 created" in item.value for item in app.success)
        app.radio(key="active_page").set_value("My Tickets")
        app.run()
    assert any("#TKT-1048" in element.value for element in app.markdown)
