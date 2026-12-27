"""Run from the repo root: python -B -m unittest -v tests.test_review_discovery_cadence."""
import asyncio
import tempfile
import unittest
from datetime import datetime
from unittest import mock
from zoneinfo import ZoneInfo

from tests.test_network import config, network, row, server


class DiscoveryCadence(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.net = network.Network(tmp.name, server.normalise_channel, config())
        self.net.store.initialize()
        self.net.enabled = True
        self.now = datetime(2026, 1, 15, 19, tzinfo=ZoneInfo('America/Los_Angeles')).timestamp()
        self.net.started_at = self.now

    async def test_healthy_youtube_not_stale_before_next_poll(self):
        n, t = self.net, self.now
        now = t + network.INTERVALS['youtube'] - 1
        n.record_poll('youtube', now=t)
        n.record_poll('twitch', now=now)
        n.notify_founder = mock.AsyncMock()
        await n.check_incidents(now)
        self.assertEqual((n.snapshot()['sources']['youtube']['delayed'], n.notify_founder.await_count), (False, 0))

    async def test_youtube_listing_survives_next_poll_start(self):
        n, t = self.net, self.now
        n.store.upsert_presence('youtube', [row()], t)
        listing = n.store.channels()[0]['listing_id']
        n.store.set_listing(listing, opted_in=True)
        n.store.record_supplied_channel(listing, 'youtube', '@streamer')
        n.store.bind_verified_channel(listing, 'youtube', '@streamer', '42')
        n.store.set_listing(listing, review_status='reviewed')
        self.assertEqual(len(n.store.discovery(t)), 1)
        self.assertEqual(len(n.store.discovery(t + network.INTERVALS['youtube'] + 1)), 1)

    async def test_stuck_incident_notification_does_not_block_maintenance(self):
        n = self.net
        reached = asyncio.Event()
        async def stuck(_):
            reached.set()
            await asyncio.Event().wait()
        sleeper = asyncio.sleep
        async def stop_after_tick(_):
            n.stopping.set()
            await sleeper(0)
        # The short budget targets the stalled incident, not thread/SQLite startup.
        # Stub the other steps here so evening runs also stay offline.
        with mock.patch.object(network.time, 'time', return_value=self.now + 900), \
                mock.patch.object(n, 'offload', new_callable=mock.AsyncMock), \
                mock.patch.object(n, 'surface_tick', new_callable=mock.AsyncMock), \
                mock.patch.object(n, 'check_alerts', new_callable=mock.AsyncMock), \
                mock.patch.object(network, 'MAINTAIN_TIMEOUT', 0.03), \
                mock.patch.object(n, 'notify_founder', side_effect=stuck), \
                mock.patch.object(network.asyncio, 'sleep', side_effect=stop_after_tick):
            task = asyncio.create_task(n.maintain())
            with self.assertLogs('network', level='WARNING') as logs:
                await asyncio.wait_for(reached.wait(), 1)
                done, _ = await asyncio.wait({task}, timeout=0.5)
                if not done:
                    task.cancel()
                    await asyncio.gather(task, return_exceptions=True)
                self.assertIn(task, done, 'maintenance did not finish a tick after incident handling stalled')
            self.assertIn('Discovery maintenance: TimeoutError', ' '.join(logs.output))
