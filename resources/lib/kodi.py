# coding: utf-8
from __future__ import print_function, division, absolute_import

import re
from datetime import date

try:
    import xbmc
except ImportError:
    xbmc = None


def major_version():
    verstr = xbmc.getInfoLabel('System.BuildVersion')
    match = re.match(r'(\d+)\.', verstr)
    if match:
        return int(match.group(1))
    return None


def set_video_date(item, tag, value):
    try:
        day = date.fromisoformat((value or '')[:10])
    except ValueError:
        return False

    item.setDateTime(day.strftime('%d.%m.%Y'))
    tag.setYear(day.year)
    tag.setFirstAired(day.isoformat())
    tag.setDateAdded(day.isoformat() + ' 00:00:00')
    return True


def log(msg):
    if xbmc:
        xbmc.log(msg)
    else:
        print(msg)
