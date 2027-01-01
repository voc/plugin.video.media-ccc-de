# coding: utf-8
from __future__ import print_function, division, absolute_import

import operator
import sys

import routing
import xbmcplugin
from xbmc import Actor, VideoStreamDetail
from xbmcgui import ListItem
from xbmcplugin import (addDirectoryItem, addSortMethod, endOfDirectory,
    setResolvedUrl, setContent)

from resources.lib import http, kodi, settings
from resources.lib.helpers import maybe_json, calc_aspect

plugin = routing.Plugin()


@plugin.route('/')
@plugin.route('/dir/<path:subdir>')
def show_dir(subdir=''):
    try:
        data = get_index_data()
    except http.FetchError:
        return

    subdirs = set()
    if subdir == '':
        depth = 0

        addDirectoryItem(plugin.handle, plugin.url_for(show_live),
                         ListItem('Live Streaming'), True)
    else:
        depth = len(subdir.split('/'))

    for event in sorted(data, key=operator.itemgetter('title')):
        top, down, children = split_pathname(event['slug'], depth)

        if top != subdir or down in subdirs:
            continue
        if children:
            addDirectoryItem(plugin.handle, plugin.url_for(show_dir,
                             subdir=build_path(top, down)),
                             ListItem(down.title()), True)
            subdirs.add(down)
        else:
            item = ListItem(event['title'])
            item.setLabel2(event['acronym'])
            item.setArt({'thumb': event['logo_url']})

            tag = item.getVideoInfoTag()
            tag.setPlot(event.get('description') or '')
            kodi.set_video_date(item, tag, event.get('event_last_released_at'))

            url = plugin.url_for(show_conference, conf=event['url'].rsplit('/', 1)[1])
            addDirectoryItem(plugin.handle, url, item, True)

    addSortMethod(plugin.handle, xbmcplugin.SORT_METHOD_DATE)
    addSortMethod(plugin.handle, xbmcplugin.SORT_METHOD_LABEL_IGNORE_THE)
    endOfDirectory(plugin.handle)


@plugin.route('/conference/<conf>')
def show_conference(conf):
    data = None
    relive = None
    try:
        data = http.fetch_data('conferences/' + conf)
    except http.FetchError:
        return

    try:
        relive = http.fetch_relive_index().by_conference(conf)
    except http.FetchError:
        pass # gui error shown by http class

    setContent(plugin.handle, 'movies')

    aspect = calc_aspect(maybe_json(data, 'aspect_ratio', '16:9'))

    for event in sorted(data['events'], key=operator.itemgetter('title')):
        # Add promoted indicator to title
        title = event['title']
        if maybe_json(event, 'promoted', False):
            title = '★ ' + title

        item = ListItem(title)
        item.setArt(
            {
                'thumb': event['thumb_url'],
                'poster': maybe_json(event, 'poster_url', ''),
            }
        )
        item.setProperty('IsPlayable', 'true')

        tag = item.getVideoInfoTag()
        persons = event.get('persons') or []
        length = event.get('length') or 0
        tag.setCast([Actor(name) for name in persons])
        if persons:
            tag.setWriters([', '.join(persons)])
        tag.setGenres(event.get('tags') or [])
        tag.setPlot(event.get('description') or '')
        tag.setTagLine(event.get('subtitle') or '')
        tag.setPlaycount(event.get('view_count') or 0)
        tag.setDuration(length)
        tag.setMediaType('video')

        release_date = event.get('release_date')
        event_date = event.get('date')
        if release_date and event_date:
            tag.setPremiered(event_date)
        if not kodi.set_video_date(item, tag, release_date):
            kodi.set_video_date(item, tag, event_date)

        tag.addVideoStream(VideoStreamDetail(
            duration=max(0, length), aspect=aspect or 0.0))

        url = plugin.url_for(resolve_event,
                             event=event['url'].rsplit('/', 1)[1])
        addDirectoryItem(plugin.handle, url, item, False)

    if relive is not None:
        relive_item = ListItem('ReLive (unreleased)')
        url = plugin.url_for(show_relive, conf=conf)
        addDirectoryItem(plugin.handle, url, relive_item, True)

    addSortMethod(plugin.handle, xbmcplugin.SORT_METHOD_LABEL_IGNORE_THE)
    addSortMethod(plugin.handle, xbmcplugin.SORT_METHOD_PLAYCOUNT)
    addSortMethod(plugin.handle, xbmcplugin.SORT_METHOD_DATE)
    addSortMethod(plugin.handle, xbmcplugin.SORT_METHOD_VIDEO_RUNTIME)
    endOfDirectory(plugin.handle)


@plugin.route('/relive/<conf>')
def show_relive(conf):
    data = None
    try:
        relive = http.fetch_relive_index().by_conference(conf)
        data = http.fetch_relive_recordings(relive.get_url())
    except http.FetchError:
        return

    setContent(plugin.handle, 'movies')

    data = data.unreleased()

    for recording in data:
        item = ListItem(recording.title)
        item.setArt({'thumb':  recording.get_thumb_url()})
        item.setProperty('IsPlayable', 'true')

        tag = item.getVideoInfoTag()
        tag.setPlot(recording.room or '')
        tag.addVideoStream(VideoStreamDetail(duration=recording.duration or 0))

        addDirectoryItem(plugin.handle, recording.get_video_url(), item, False)

    endOfDirectory(plugin.handle)


@plugin.route('/event/<event>')
@plugin.route('/event/<event>/<quality>/<format>')
def resolve_event(event, quality=None, format=None):
    if quality not in settings.QUALITY:
        quality = settings.get_quality(plugin)
    if format not in settings.FORMATS:
        format = settings.get_format(plugin)

    data = None
    try:
        data = http.fetch_recordings(event)
    except http.FetchError:
        return
    want = data.recordings_sorted(quality, format)

    if len(want) > 0:
        http.count_view(event, want[0].url)
        setResolvedUrl(plugin.handle, True, ListItem(path=want[0].url, offscreen=True))


@plugin.route('/live')
def show_live():
    quality = settings.get_quality(plugin)
    format = settings.get_format(plugin)
    prefer_dash = settings.prefer_dash(plugin)

    data = None
    try:
        data = http.fetch_live()
    except http.FetchError:
        return

    if len(data.conferences) == 0:
        entry = ListItem('No live event currently, go watch some recordings!')
        addDirectoryItem(plugin.handle, plugin.url_for(show_dir), entry, True)

    for conference in data.conferences:
        for room in conference.rooms:
            want = room.streams_sorted(quality, format, prefer_dash)

            # Assumption: want now starts with the "best" alternative,
            # followed by an arbitrary number of translations, after which
            # the first "worse" non-translated stream follows.

            for id, stream in enumerate(want):
                if id > 0 and not stream.translated:
                    break
                extra = ''
                if stream.translated:
                    extra = ' (Translated %i)' % id if id > 1 else ' (Translated)'
                talk_title = ' >> ' + room.current_talk_title if room.current_talk_title != '' else ''
                item = ListItem(conference.name + ': ' + room.display + talk_title + extra)
                if room.art:
                    item.setArt(room.art)
                item.setProperty('IsPlayable', 'true')
                if stream.type == 'dash':
                    item.setMimeType('application/dash+xml')
                    item.setContentLookup(False)
                    item.setProperty('inputstream', 'inputstream.adaptive')
                    if kodi.major_version() < 22:
                        item.setProperty('inputstream.adaptive.manifest_type', 'mpd')

                addDirectoryItem(plugin.handle, stream.url, item, False)

                # MPEG-DASH includes all translated streams
                if stream.type == 'dash':
                    break

    endOfDirectory(plugin.handle)


# FIXME: @plugin.cached()
def get_index_data():
    return http.fetch_data('conferences')['conferences']


def split_pathname(name, depth):
    path = name.split('/')
    top = '/'.join(path[0:depth])
    if depth < len(path):
        down = path[depth]
    else:
        down = None
    children = len(path) - 1 > depth
    return (top, down, children)


def build_path(top, down):
    if top == '':
        return down
    else:
        return '/'.join((top, down))


if __name__ == '__main__':
    plugin.run(argv=sys.argv)
