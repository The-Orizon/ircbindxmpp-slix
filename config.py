#!/usr/bin/env python

import config

XMPP = {
    'JID': 'orzbot@orz.chat/bot',
    'server': 'localhost',
    'port': 5222,
    'password': "replace-xmpp-passwd",
    'forward': [('orz@erhandsome.org', '##Orz'), ('orz@orz.chat', '##Orz')],
    'debug': True,
}

IRC = {
    'server': 'irc.libera.chat',
    'port': 6697,
    'ssl': True,
    'nick': 'OrzXMPP',
    'password': '', # Leave this empty if you do not have a password
    'forward': [('##Orz', 'orz@erhandsome.org'), ('##Orz', 'orz@orz.chat')]
}

# vim: et ft=python sts=4 sw=4 ts=4
