# coding: utf-8
from __future__ import print_function, division, absolute_import

from .recording import Recordings
from .testdata import getfile


def test_recordings():
    r = Recordings(SampleJson)
    assert len(r.recordings) == 9
    recordings = r.recordings_sorted("hd", "mp4")
    assert len(recordings) == 6
    preferred = recordings[0]
    assert preferred.hd is True
    assert preferred.format == 'mp4'
    assert preferred.folder == 'h264-hd'
    assert len(preferred.languages) == 2


def test_minimal_broken_json():
    r = Recordings(MinimalBrokenJson)
    assert len(r.recordings) == 2
    recordings = r.recordings_sorted("hd", "mp4")
    assert len(recordings) == 2
    preferred = recordings[0]
    assert preferred.hd is True
    assert preferred.format == 'mp4'
    assert len(preferred.languages) == 1


def test_subtitle_urls():
    r = Recordings({'recordings': [
        {'mime_type': 'video/mp4', 'recording_url': 'talk.mp4'},
        {'mime_type': 'text/vtt', 'recording_url': 'talk-eng.vtt'},
        {'mime_type': 'application/x-subrip', 'recording_url': 'talk-deu.srt'},
    ]})
    assert r.subtitle_urls() == ['talk-eng.vtt', 'talk-deu.srt']


def test_no_subtitles():
    assert Recordings(MinimalBrokenJson).subtitle_urls() == []


# From https://api.media.ccc.de/public/events/2893
SampleJson = getfile('recording_full.json')
MinimalBrokenJson = getfile('recording_minimal.json')
