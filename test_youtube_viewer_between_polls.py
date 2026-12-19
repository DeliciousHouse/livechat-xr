"""Run from repo root: PYTHONPATH=tests python -B -m unittest test_youtube_viewer_between_polls."""
import unittest
from unittest.mock import patch

import test_inspection as fixtures
import network


class ViewerFreshness(fixtures.Boundary):
    def test_existing_youtube_watch_survives_between_polls(self):
        store = self.net.store
        store.set_listing(self.lid, opted_in=False)
        handle, channel, video = '@fixture', 'UCfixture', 'abcdefghijk'
        store.upsert_presence('youtube', [dict(platform_id=channel, handle=handle,
            stream_id=video, title='Synthetic', viewers=2, game=network.GAME)], self.now)
        lid = next(c['listing_id'] for c in store.channels() if c['platform'] == 'youtube')
        store.record_supplied_channel(lid, 'youtube', handle)
        store.bind_verified_channel(lid, 'youtube', handle, channel)
        store.set_listing(lid, opted_in=True, review_status='reviewed')
        packet = self.viewer.read()
        token = next(iter(packet['watches']))
        path = '/go/' + token
        self.assertEqual(self.request(path=path)[0], 303)
        with patch.object(network.time, 'time', return_value=self.now + 1860):
            status, _, page = self.request()
            watch, headers, _ = self.request(path=path)
        with self.subTest(surface='/live'):
            self.assertEqual(status, 200)
            self.assertIn('Watch on YouTube', page, 'YouTube row missing from viewer after 31 minutes')
        with self.subTest(surface='/go'):
            self.assertEqual(watch, 303)
            self.assertEqual(headers['Location'], 'https://www.youtube.com/watch?v=' + video)


def load_tests(loader, tests, pattern):
    return unittest.TestSuite([ViewerFreshness('test_existing_youtube_watch_survives_between_polls')])
