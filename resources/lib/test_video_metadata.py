# coding: utf-8
import runpy
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from resources import lib


def test_listing_video_metadata(monkeypatch):
    conference, talk, undated, recording_item = (Mock() for _ in range(4))
    items = [Mock(), conference, talk, undated, Mock(), recording_item]
    xbmc = SimpleNamespace(
        Actor=lambda name: ('actor', name),
        VideoStreamDetail=lambda **fields: fields)
    monkeypatch.setitem(sys.modules, 'xbmc', xbmc)
    monkeypatch.setitem(sys.modules, 'xbmcgui', SimpleNamespace(
        ListItem=Mock(side_effect=items)))
    monkeypatch.setitem(sys.modules, 'xbmcplugin', Mock())
    monkeypatch.setitem(sys.modules, 'routing', SimpleNamespace(
        Plugin=lambda: SimpleNamespace(route=lambda path: lambda fn: fn,
                                       handle=1, url_for=Mock())))

    recording = SimpleNamespace(
        title='Recording', room='Room', duration=600,
        get_thumb_url=lambda: '', get_video_url=lambda: 'recording.mp4')
    relive = SimpleNamespace(get_url=lambda: 'index.json')
    http = SimpleNamespace(
        FetchError=RuntimeError,
        fetch_data=Mock(side_effect=[
            {'conferences': [{
                'slug': 'conf', 'title': 'Conference', 'acronym': 'CONF',
                'logo_url': '', 'url': 'conferences/conf',
                'description': 'Conference description',
                'event_last_released_at': '2026-12-30T12:00:00Z',
            }]},
            {'aspect_ratio': '4:3', 'events': [{
                'title': 'Talk', 'url': 'events/talk', 'thumb_url': '',
                'persons': ['Alice', 'Bob'], 'tags': ['Hardware / Software'],
                'description': 'Talk description', 'subtitle': 'Subtitle',
                'date': '2026-12-29T12:00:00Z', 'release_date': '2027-01-01',
                'view_count': 17, 'length': 900,
            }, {
                'title': 'Without date or runtime', 'url': 'events/undated',
                'thumb_url': '',
            }]},
        ]),
        fetch_relive_index=lambda: SimpleNamespace(
            by_conference=lambda _: relive),
        fetch_relive_recordings=lambda _: SimpleNamespace(
            unreleased=lambda: [recording]))
    monkeypatch.setattr(lib, 'http', http, raising=False)
    addon_path = Path(__file__).resolve().parents[2] / 'addon.py'
    addon = runpy.run_path(str(addon_path))

    addon['show_dir']()
    addon['show_conference']('conf')
    addon['show_relive']('conf')

    for item in items:
        item.setInfo.assert_not_called()
        item.addStreamInfo.assert_not_called()

    conference.setDateTime.assert_called_once_with('30.12.2026')
    conference_tag = conference.getVideoInfoTag.return_value
    conference_tag.setPlot.assert_called_once_with('Conference description')
    conference_tag.setDateAdded.assert_called_once_with('2026-12-30 00:00:00')
    talk.setDateTime.assert_called_once_with('01.01.2027')
    tag = talk.getVideoInfoTag.return_value
    tag.setPlot.assert_called_once_with('Talk description')
    tag.setTagLine.assert_called_once_with('Subtitle')
    tag.setCast.assert_called_once_with([('actor', 'Alice'), ('actor', 'Bob')])
    tag.setWriters.assert_called_once_with(['Alice, Bob'])
    tag.setGenres.assert_called_once_with(['Hardware / Software'])
    tag.setYear.assert_called_once_with(2027)
    tag.setFirstAired.assert_called_once_with('2027-01-01')
    tag.setDateAdded.assert_called_once_with('2027-01-01 00:00:00')
    tag.setPremiered.assert_called_once_with('2026-12-29T12:00:00Z')
    tag.setPlaycount.assert_called_once_with(17)
    tag.setDuration.assert_called_once_with(900)
    tag.setMediaType.assert_called_once_with('video')
    tag.addVideoStream.assert_called_once_with({
        'duration': 900, 'aspect': 4 / 3})

    undated.setDateTime.assert_not_called()
    undated_tag = undated.getVideoInfoTag.return_value
    undated_tag.addVideoStream.assert_called_once_with({
        'duration': 0, 'aspect': 4 / 3})
    recording_tag = recording_item.getVideoInfoTag.return_value
    recording_tag.setPlot.assert_called_once_with('Room')
    recording_tag.addVideoStream.assert_called_once_with({'duration': 600})
