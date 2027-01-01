# coding: utf-8
import sys
from unittest.mock import Mock, patch


def directory(path, conferences):
    routing = Mock()
    routing.Plugin.return_value.route.side_effect = lambda path: lambda fn: fn
    gui = Mock()
    plugin = Mock()
    modules = {'routing': routing, 'xbmcgui': gui, 'xbmcplugin': plugin,
               'requests': Mock()}
    with patch.dict(sys.modules, modules):
        import addon
        with patch.object(addon, 'get_index_data', return_value=conferences):
            addon.show_dir(path)
    labels = [call.args[0] for call in gui.ListItem.call_args_list]
    sorts = [call.args[1] for call in plugin.addSortMethod.call_args_list]
    return labels, sorts, plugin


def conference(slug, acronym, title):
    return {'slug': 'congress/' + slug, 'acronym': acronym, 'title': title,
            'logo_url': '', 'url': 'conferences/' + acronym}


def test_congress_order():
    conferences = [
        conference('2017', '34c3', '34C3: TUWAT'),
        conference('35C3/oio', '35C3-oio', 'Open Infrastructure'),
        conference('2024-meta', '38c3-meta', '38C3: Clips'),
        conference('35C3/chaoswest', '35c3-chaoswest', 'ChaosWest'),
        conference('2024', '38c3', '38C3: Illegal Instructions'),
        conference('2018', '35c3', '35C3: Refreshing Memories'),
    ]
    labels, sorts, plugin = directory('congress', conferences)
    assert labels == ['38C3: Illegal Instructions', '38C3: Clips',
                      '35C3: Refreshing Memories', '35C3', '34C3: TUWAT']
    assert sorts == [plugin.SORT_METHOD_UNSORTED, plugin.SORT_METHOD_DATE,
                     plugin.SORT_METHOD_LABEL_IGNORE_THE]

    labels, sorts, plugin = directory('congress/35C3', conferences)
    assert labels == ['ChaosWest', 'Open Infrastructure']
    assert sorts == [plugin.SORT_METHOD_DATE,
                     plugin.SORT_METHOD_LABEL_IGNORE_THE]
