# coding: utf-8
from .helpers import browse_entries


def test_browse_folders_by_label():
    folders, _ = browse_entries([
        {'slug': 'gpn/23', 'title': 'A'},
        {'slug': 'ccc/38c3', 'title': 'B'},
        {'slug': 'camp/2023', 'title': 'Z'},
        {'slug': 'ccc/39c3', 'title': 'C'},
    ], '')
    assert folders == [('camp', 'Camp'), ('ccc', 'CCC'), ('gpn', 'GPN')]


def test_browse_nested_conferences_by_title():
    first = {'slug': 'ccc/z', 'title': 'Beta'}
    second = {'slug': 'ccc/a', 'title': 'alpha'}
    folders, conferences = browse_entries([
        second, first,
        {'slug': 'ccc/camp/2023', 'title': 'Camp'},
        {'slug': 'cccamp/2023', 'title': 'Other'},
    ], 'ccc')
    assert folders == [('ccc/camp', 'Camp')]
    assert conferences == [first, second]
