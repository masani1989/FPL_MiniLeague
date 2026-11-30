import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from backend import scheduler


@pytest.mark.asyncio
async def test_announce_lms_elimination_sends_from_db():
    with patch(
        "backend.scheduler.get_recent_completed_gameweek",
        new_callable=AsyncMock,
        return_value=(3, True),
    ), patch(
        "backend.scheduler.db.get_lms_contest", new_callable=AsyncMock, return_value={"id": 1}
    ), patch(
        "backend.scheduler.db.get_lms_eliminated_managers",
        new_callable=AsyncMock,
        return_value=[{
            "manager_id": 5,
            "player_name": "Alice",
            "eliminated_gw": 3,
            "coin_toss_required": False,
        }],
    ), patch(
        "backend.scheduler.db.get_lms_standings_rows",
        new_callable=AsyncMock,
        return_value=[
            {"player_name": "Bob", "is_alive": True},
            {"player_name": "Charlie", "is_alive": True},
        ],
    ), patch(
        "backend.scheduler._send_to_active_chats", new_callable=AsyncMock
    ) as mock_send:
        await scheduler.announce_lms_elimination(MagicMock())

    mock_send.assert_awaited_once()
    args, _ = mock_send.call_args
    # _send_to_active_chats(telegram_app, text, kind, trigger_key)
    assert args[2] == "lms_elimination"
    assert args[3] == "gw_3"
    assert "Alice" in args[1]
    assert "eliminated" in args[1]


@pytest.mark.asyncio
async def test_announce_lms_elimination_falls_back_to_runner():
    ok_summary = {
        "status": "ok",
        "gw": 3,
        "eliminated": {
            "manager_id": 5,
            "player_name": "Alice",
            "coin_toss_required": False,
        },
        "alive": [1, 2],
        "completed": False,
        "standings": [],
    }
    with patch(
        "backend.scheduler.run_lms_for_gw", new_callable=AsyncMock, return_value=ok_summary
    ) as mock_run, patch(
        "backend.scheduler.get_recent_completed_gameweek",
        new_callable=AsyncMock,
        return_value=(3, True),
    ), patch(
        "backend.scheduler.db.get_lms_contest", new_callable=AsyncMock, return_value={"id": 1}
    ), patch(
        "backend.scheduler.db.get_lms_eliminated_managers",
        new_callable=AsyncMock,
        return_value=[],
    ), patch(
        "backend.scheduler._send_to_active_chats", new_callable=AsyncMock
    ) as mock_send:
        await scheduler.announce_lms_elimination(MagicMock())

    mock_run.assert_awaited_once_with(3)
    mock_send.assert_awaited_once()
    args, _ = mock_send.call_args
    assert args[2] == "lms_elimination"
    assert args[3] == "gw_3"
    assert "Alice" in args[1]
    assert "eliminated" in args[1]


@pytest.mark.asyncio
async def test_announce_lms_elimination_skips_when_no_db_result_and_runner_skips():
    skipped_summary = {
        "status": "skipped",
        "reason": "gameweek not finished",
        "gw": 3,
    }
    with patch(
        "backend.scheduler.run_lms_for_gw", new_callable=AsyncMock, return_value=skipped_summary
    ) as mock_run, patch(
        "backend.scheduler.get_recent_completed_gameweek",
        new_callable=AsyncMock,
        return_value=(3, True),
    ), patch(
        "backend.scheduler.db.get_lms_contest", new_callable=AsyncMock, return_value={"id": 1}
    ), patch(
        "backend.scheduler.db.get_lms_eliminated_managers",
        new_callable=AsyncMock,
        return_value=[],
    ), patch(
        "backend.scheduler._send_to_active_chats", new_callable=AsyncMock
    ) as mock_send:
        await scheduler.announce_lms_elimination(MagicMock())

    mock_run.assert_awaited_once_with(3)
    mock_send.assert_not_awaited()


@pytest.mark.asyncio
async def test_announce_lms_elimination_skips_when_no_finished_gw():
    with patch(
        "backend.scheduler.run_lms_for_gw", new_callable=AsyncMock
    ) as mock_run, patch(
        "backend.scheduler.get_recent_completed_gameweek",
        new_callable=AsyncMock,
        return_value=(0, False),
    ), patch(
        "backend.scheduler._send_to_active_chats", new_callable=AsyncMock
    ) as mock_send:
        await scheduler.announce_lms_elimination(MagicMock())

    mock_run.assert_not_awaited()
    mock_send.assert_not_awaited()