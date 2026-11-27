#!/usr/bin/env python

import os
import re
import asyncio
import slixmpp
import socket
import sys
import time
import logging

import config
import libirc


def FilterBadChars(s):
    s = re.sub('\x03[0-9]{1,2}(,[0-9]{1,2})?|[\x02\x03\x0f\x16\x1d\x1f]', '', s)
    return re.sub('[\\x00-\\x08\\x0b\\x0c\\x0e-\\x1f]', '\ufffd', s)


class XMPPBot(slixmpp.ClientXMPP):

    def __init__(self, jid, password):
        slixmpp.ClientXMPP.__init__(self, jid, password)
        self.add_event_handler("session_start", self.session_start)
        self.add_event_handler("disconnected", self.disconnected_handler)
        self.add_event_handler("message", self.message)

    def session_start(self, event):
        self.send_presence()
        self.get_roster()

    def disconnected_handler(self, event):
        self.connect()

    def message(self, msg):
        try:
            if msg['type'] not in ('chat', 'normal'):
                return
            from_jid = msg['from'].bare
            for i in config.XMPP['forward']:
                if i[0] == from_jid:
                    for l in msg['body'].splitlines():
                        sys.stderr.write('< %s\n' % l)
                        irc.say(i[1], '(XMPP) %s' % l)
        except UnicodeEncodeError:
            pass
        except socket.error:
            try:
                self.disconnect(wait=True)
            except:
                pass
            time.sleep(10)
            sys.stderr.write("Restarting...\n")
            try:
                os.execlp("python3", "python3", __file__)
            except:
                os.execlp("python", "python", __file__)
        except Exception as e:
            sys.stderr.write('Exception: %s\n' % e)

if __name__ == '__main__':
    if config.XMPP['debug']:
        logging.basicConfig(level=logging.DEBUG,
                                format='%(levelname)-8s %(message)s')

    try:
        irc = libirc.IRCConnection()
        irc.connect((config.IRC['server'], config.IRC['port']), use_ssl=config.IRC['ssl'])
        irc.setnick(config.IRC['nick'])
        irc.setuser()
        if config.IRC['password']:
            irc.say('NickServ', 'identify %s' % config.IRC['password'])
        for i in config.IRC['forward']:
            irc.join(i[0])

        xmpp = XMPPBot(config.XMPP['JID'], config.XMPP['password'])
        xmpp.register_plugin('xep_0030')  # Service Discovery
        xmpp.register_plugin('xep_0004')  # Data Forms
        xmpp.register_plugin('xep_0060')  # PubSub
        xmpp.register_plugin('xep_0199')  # XMPP Ping

        xmpp.connect((config.XMPP['server'], config.XMPP['port']))

        # Hack: create a XMPP event loop, but in a stopped state.
        xmpp_loop = asyncio.get_event_loop()

        while irc.sock:
            time.sleep(0.1)

            # Hack: set the XMPP event loop in a stopped state,
            # so run_forever() is non-blocking.
            xmpp_loop.call_soon(xmpp_loop.stop)

            # Run the IRC and XMPP event loops once.
            xmpp_loop.run_forever()
            line = irc.parse(block=False)

            if not line:
                continue
            if line['cmd'] == 'PRIVMSG':
                if not line['msg']:
                    continue
                if line['msg'].startswith('\x01ACTION '):
                    msg = '* %s (IRC) %s' % (line['nick'], FilterBadChars(line['msg'][8:].rstrip('\x01')))
                else:
                    msg = '%s (IRC): %s' % (line['nick'], FilterBadChars(line['msg']))
                for i in config.IRC['forward']:
                    if line['dest'] == i[0]:
                        sys.stderr.write('> %s\n' % FilterBadChars(line['msg']))
                        xmpp.send_message(mto=i[1], mbody=msg, mtype='chat')
        else:
            raise socket.error
    except KeyboardInterrupt:
        sys.stderr.write('Quit now.\n')
        xmpp.disconnect(wait=True)
        irc.quit()
    except UnicodeEncodeError:
        pass
    except SystemExit:
        raise
    except socket.error:
        try:
            xmpp.disconnect(wait=True)
        except:
            pass
        time.sleep(10)
        sys.stderr.write("Restarting, socket.error!\n")
        try:
            os.execlp("python3", "python3", __file__)
        except:
            os.execlp("python", "python", __file__)
    except Exception as e:
        sys.stderr.write('Exception: %s\n' % e)

# vim: et ft=python sts=4 sw=4 ts=4
