"""Offline coverage of collector, operational, and inspection freshness boundaries."""
import asyncio
import re
import tempfile
import unittest
from unittest import mock

from tests.test_network import config, network, row, server
from tests.test_network_operations import evening
import inspection


class DiscoveryFreshness(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.net = network.Network(tmp.name, server.normalise_channel, config())
        self.net.store.initialize()
        self.net.enabled = True
        self.net.started_at = self.now = evening()
        self.net.discord = mock.AsyncMock(side_effect=AssertionError('unexpected Discord request'))
        self.addCleanup(self.net.discord.assert_not_awaited)

    def bind(self, platform, fixture, listing=None, *, seen=None):
        s = self.net.store
        s.upsert_presence(platform, [fixture], self.now if seen is None else seen)
        if listing is None: listing = s.channels()[-1]['listing_id']
        s.set_listing(listing, opted_in=True)
        handle = '@streamer' if platform == 'youtube' else fixture['handle']
        s.record_supplied_channel(listing, platform, handle)
        s.bind_verified_channel(listing, platform, handle, fixture['platform_id'])
        s.set_listing(listing, review_status='reviewed')
        return listing

    async def test_incident_and_admin_agree_at_platform_boundaries(self):
        n, t = self.net, self.now
        n.notify_founder = mock.AsyncMock()
        with mock.patch.object(server, 'discovery', n), mock.patch.object(server.loop, 'is_running', return_value=True):
            for platform, limit in (('youtube', 2460), ('twitch', 900)):
                with self.subTest(platform=platform):
                    other = 'twitch' if platform == 'youtube' else 'youtube'
                    n.record_poll(platform, now=t)
                    n.record_poll(other, now=t + limit - 1)
                    for age, expected in ((limit - 1, True), (limit, False)):
                        with mock.patch.object(network.time, 'time', return_value=t + age):
                            self.assertEqual('all sources current' in server.network_incidents(), expected)
                            await n.check_incidents()
                            self.assertEqual(n.snapshot()['sources'][platform]['delayed'], not expected)
                    now = t + limit
                    await n.check_incidents(now)
                    self.assertEqual(n.notify_founder.await_count, 1)
                    n.record_poll(platform, now=now + 1)
                    await n.check_incidents(now + 1)
                    self.assertTrue(n.snapshot()['sources'][platform]['delayed'])
                    n.record_poll(platform, now=now + 2)
                    await n.check_incidents(now + 2)
                    self.assertFalse(n.snapshot()['sources'][platform]['delayed'])
                    self.assertEqual(n.notify_founder.await_count, 2)
                    n.notify_founder.reset_mock()

    async def test_operational_render_and_watch_expire_together(self):
        n, t = self.net, self.now
        for platform, limit in (('youtube', 2460), ('twitch', 1800)):
            with self.subTest(platform=platform):
                self.bind(platform, dict(row(), stream_id='abcdefghijk'))
                with mock.patch.object(network.time, 'time', return_value=t + limit - 1):
                    live = (await n.render_live())['content']
                    self.assertIn(f'last seen {(limit - 1) // 60} min ago', live)
                    self.assertEqual((await n.render_live(scheduled=True))['content'], live)
                    self.assertRegex(live, r'/go/[\w-]{22}')
                    key = re.search(r'/go/([\w-]{22})', live)[1]
                    self.assertIsNotNone(n.resolve_go(key))
                with mock.patch.object(network.time, 'time', return_value=t + limit):
                    self.assertIn('No small Pop1 streams', (await n.render_live())['content'])
                    self.assertIsNone(n.resolve_go(key))
                n.store.upsert_presence(platform, [], t + limit)

    async def test_extended_watch_rechecks_live_identity_and_consent(self):
        n, t = self.net, self.now
        fixture = dict(row(), stream_id='abcdefghijk')
        lid = self.bind('youtube', fixture)
        with mock.patch.object(network.time, 'time', return_value=t + 2000):
            for cause in ('stream-changed', 'offline', 'optout'):
                with self.subTest(cause=cause):
                    n.store.upsert_presence('youtube', [fixture], t)
                    live = (await n.render_live())['content']
                    self.assertRegex(live, r'/go/[\w-]{22}')
                    key = re.search(r'/go/([\w-]{22})', live)[1]
                    self.assertEqual(n.resolve_go(key), 'https://www.youtube.com/watch?v=abcdefghijk')
                    if cause == 'stream-changed':
                        n.store.upsert_presence('youtube', [dict(fixture, stream_id='lmnopqrstuv')], t + 2000)
                        refreshed = (await n.render_live())['content']
                        self.assertNotIn('/go/' + key, refreshed)
                        self.assertRegex(refreshed, r'/go/[\w-]{22}')
                        new_key = re.search(r'/go/([\w-]{22})', refreshed)[1]
                        self.assertEqual(n.resolve_go(new_key), 'https://www.youtube.com/watch?v=lmnopqrstuv')
                    else:
                        if cause == 'offline': n.store.upsert_presence('youtube', [], t + 2000)
                        else: n.store.set_listing(lid, opted_in=False, now=t + 2000)
                        self.assertEqual(n.store.discovery(), [])
                    self.assertIsNone(n.resolve_go(key))

    async def test_extended_presence_is_not_title_proof_evidence(self):
        n, t = self.net, self.now
        self.bind('youtube', dict(row(), stream_id='abcdefghijk'))
        n.api = mock.Mock(side_effect=[{'items': []}, {'items': [{
            'snippet': {'channelId': '42', 'title': 'proof-marker'},
            'liveStreamingDetails': {'actualStartTime': 'fixture'},
        }]}])
        with mock.patch.object(network.time, 'time', return_value=t + 1799):
            self.assertTrue(await n.proof_visible('youtube', '@streamer', '42', 'proof-marker'))
        n.api.reset_mock(side_effect=True)
        n.api.return_value = {'items': []}
        with mock.patch.object(network.time, 'time', return_value=t + 1800):
            self.assertEqual(len(n.store.discovery()), 1)
            self.assertFalse(await n.proof_visible('youtube', '@streamer', '42', 'proof-marker'))
        n.api.assert_called_once()  # Channel description only; no over-age video lookup.

    def test_projection_excludes_over_age_youtube_before_limit_and_primary(self):
        n, t = self.net, self.now
        fixture = dict(row(), stream_id='abcdefghijk')
        lid = self.bind('youtube', fixture)
        export = inspection.Projection(n, 'a' * 40)
        for platform in network.INTERVALS: n.record_poll(platform, now=t)
        with mock.patch.object(network.time, 'time', return_value=t + 1799):
            packet = export.read()
            key, destination = next(iter(packet['watches'].items()))
            self.assertEqual(destination, 'https://www.youtube.com/watch?v=abcdefghijk')
            self.assertEqual(export.presenter.resolve_go(key, limit=201, inspection=True), destination)
            n.store.upsert_presence('youtube', [dict(fixture, viewers=None)], t)
            self.assertEqual(export.read()['availability'], 'unavailable')
        # Old YouTube sorts first by listing ID; a fresh Twitch row must fill a bounded lookup.
        self.bind('twitch', row(), seen=t + 1800)
        n.record_poll('youtube', now=t)
        n.record_poll('twitch', now=t + 1800)
        with mock.patch.object(network.time, 'time', return_value=t + 1800):
            self.assertIsNone(export.presenter.resolve_go(key, limit=201, inspection=True))
            with self.assertRaisesRegex(ValueError, 'expired observation'):
                inspection.validate(inspection.encode(packet), export.revision, export.digest)
            self.assertEqual(n.store.live_channels(limit=1)[0]['platform'], 'youtube')
            packet = export.read()
            self.assertEqual((packet['schema'], packet['source_revision'], packet['source_digest']),
                             (1, export.revision, export.digest))
            self.assertEqual((packet['eligible_count'], packet['unknown_primary_count']), (1, 0))
            self.assertEqual(set(packet['watches'].values()), {'https://www.twitch.tv/streamer'})
            self.assertNotIn('YouTube viewers:', packet['text'])
            self.assertEqual(n.store.live_channels(inspection=True, limit=1)[0]['platform'], 'twitch')
            n.store.upsert_presence('twitch', [], t + 1800)
            self.assertEqual(export.read()['availability'], 'unavailable')
            self.assertEqual(n.store.matching_count(lid), (None, False))

    async def test_stalled_notice_allows_same_tick_and_next_tick(self):
        n, now = self.net, self.now + 900
        steps = []
        async def offload(fn):
            self.assertEqual(fn, n.store.expire)
            steps.append('expiry')
        async def stuck(_):
            steps.append('notice')
            try: await asyncio.Event().wait()
            finally: steps.append('notice cancelled')
        async def surface(): steps.append('surface')
        async def alerts():
            steps.append('alerts')
            if steps.count('alerts') == 2: n.stopping.set()
        async def pause(_): steps.append('pause')
        with mock.patch.object(network.time, 'time', return_value=now), \
                mock.patch.object(network, 'MAINTAIN_TIMEOUT', 0.1), \
                mock.patch.object(network.asyncio, 'sleep', side_effect=pause), \
                mock.patch.object(n, 'offload', side_effect=offload), \
                mock.patch.object(n, 'notify_founder', side_effect=stuck), \
                mock.patch.object(n, 'surface_tick', side_effect=surface), \
                mock.patch.object(n, 'check_alerts', side_effect=alerts), \
                self.assertLogs('network', level='WARNING') as logs:
            await asyncio.wait_for(n.maintain(), 2)
        self.assertEqual(steps, ['expiry', 'notice', 'notice cancelled', 'surface', 'alerts', 'pause',
                                 'expiry', 'surface', 'alerts', 'pause'])
        self.assertEqual(logs.output, ['WARNING:network:Discovery maintenance: TimeoutError'])
        self.assertFalse(n.io_tasks)

    async def test_external_cancellation_during_incident_propagates(self):
        n = self.net
        reached = asyncio.Event()
        async def stuck(_):
            reached.set()
            await asyncio.Event().wait()
        with mock.patch.object(network.time, 'time', return_value=self.now + 900), \
                mock.patch.object(n, 'notify_founder', side_effect=stuck), \
                mock.patch.object(n, 'surface_tick', new_callable=mock.AsyncMock) as surface:
            task = asyncio.create_task(n.maintain())
            try: await asyncio.wait_for(reached.wait(), 1)
            finally:
                task.cancel()
                with self.assertRaises(asyncio.CancelledError): await task
        surface.assert_not_awaited()
