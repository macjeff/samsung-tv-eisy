"""Alert when a Samsung TV's software version changes (UD Mobile and Alexa, same settings as the other alerts)."""
import json
import logging
import os

import phone_alerts
import say_alerts

LOGGER = logging.getLogger('udi_interface')
TITLE = 'Samsung TV'


def updated(ctl, ident, name, version):
    """Remember each TV's tvOS version; send an alert when it changes. The first sight is never an alert."""
    path = os.path.join(ctl.persist_dir, 'tv_versions.json')
    try:
        with open(path, 'r', encoding='utf-8') as f:
            known = json.load(f)
    except Exception:
        known = {}
    old = known.get(ident)
    if old == version:
        return
    known[ident] = version
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(known, f)
    if not old:
        return
    p = getattr(ctl, 'params', None) or {}
    skip = {x.strip().lower() for x in str(p.get('alert_skip', '')).split(',') if x.strip()}
    if 'version updated' in skip:
        return
    words = phone_alerts._wording(p, '%s software updated to %s' % (name, version), '%s: software updated to %s (was %s)' % (name, version, old))
    if phone_alerts.enabled(p):
        phone_alerts.send(ctl, TITLE, words, p)
    if say_alerts.enabled(p):
        say_alerts.say(ctl, p, TITLE, words)
    LOGGER.warning('%s: software %s -> %s', name, old, version)
