"""Run from the repository root: python -B -m unittest -v test_incident_timeout_isolation."""
import asyncio
import unittest
from unittest import mock

from tests.test_network import config, network, server
from tests.test_network_operations import evening


class IncidentTimeoutIsolation(unittest.IsolatedAsyncioTestCase):
    async def test_stalled_first_notice_does_not_drop_other_source_notice(self):
        net = network.Network('.', server.normalise_channel, config())
        net.enabled = True
        now = evening()
        net.started_at = now - 4000
        attempted = []

        async def notify(text):
            attempted.append(text.split()[0])
            if len(attempted) == 1:
                await asyncio.Event().wait()

        async def pause(_):
            if net.check_alerts.await_count == 2:
                net.stopping.set()

        with mock.patch.object(network.time, 'time', return_value=now), \
                mock.patch.object(network, 'MAINTAIN_TIMEOUT', 0.1), \
                mock.patch.object(network.asyncio, 'sleep', side_effect=pause), \
                mock.patch.object(net, 'offload', new_callable=mock.AsyncMock), \
                mock.patch.object(net, 'surface_tick', new_callable=mock.AsyncMock), \
                mock.patch.object(net, 'check_alerts', new_callable=mock.AsyncMock), \
                mock.patch.object(net, 'notify_founder', side_effect=notify):
            await asyncio.wait_for(net.maintain(), 2)
            self.assertEqual(net.check_alerts.await_count, 2)
        self.assertTrue(all(s['delayed'] for s in net.snapshot()['sources'].values()))
        self.assertCountEqual(attempted, ['Twitch', 'YouTube'])
