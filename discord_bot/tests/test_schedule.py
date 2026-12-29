from datetime import UTC, datetime
from unittest.mock import AsyncMock, patch

from django.test import SimpleTestCase

from core.models.dm import DM
from core.models.game import Game
from discord_bot.commands import schedule


class ScheduleTests(SimpleTestCase):
    async def test_every_schedule_message_is_ephemeral(self):
        ctx = AsyncMock()
        games = [
            Game(name=name, module="ABC", dm=DM(name="Alex"), datetime=datetime(2026, 3, 7, tzinfo=UTC))
            for name in ("First game", "Second game", "Third game")
        ]

        # Only one game fits per message, forcing multiple followups.
        with (
            patch.object(schedule, "DISCORD_MAX_MESSAGE_LENGTH", 100),
            patch.object(schedule, "async_get_upcoming_games", AsyncMock(return_value=games)),
        ):
            await schedule.generate_schedule.callback(ctx)

        ctx.defer.assert_awaited_once_with(ephemeral=True)
        self.assertEqual(ctx.respond.await_count, len(games))
        for game, reply in zip(games, ctx.respond.await_args_list, strict=True):
            self.assertIn(game.name, reply.args[0])
            self.assertIs(reply.kwargs.get("ephemeral"), True)

    async def test_empty_schedule_is_ephemeral(self):
        ctx = AsyncMock()
        with patch.object(schedule, "async_get_upcoming_games", AsyncMock(return_value=[])):
            await schedule.generate_schedule.callback(ctx)

        ctx.respond.assert_awaited_once()
        self.assertIs(ctx.respond.await_args.kwargs.get("ephemeral"), True)

    async def test_send_error_is_ephemeral(self):
        ctx = AsyncMock()
        ctx.respond.side_effect = [RuntimeError("send failed"), None]

        await schedule.send_escaped_message(ctx, "schedule")

        self.assertEqual(ctx.respond.await_count, 2)
        self.assertIs(ctx.respond.await_args.kwargs.get("ephemeral"), True)
