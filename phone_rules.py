"""Which node values send a phone or Alexa alert."""
TITLE = 'Samsung TV'
QUIET = ()
HOLD = {'not seen': 259200}   # label: seconds the value must last before it is sent (3 days)
# (nodedef, driver, label, bad values or 'count' or 'new', words, good values)
RULES = [
    ('samsungtv', 'GV1', 'remote control', {3}, {3: 'Not Allowed, press Connect on its node', 1: 'Allowed'}, {1}),
    ('samsungtv', 'ST', 'not seen', {0}, {0: 'for 3 days', 1: 'On'}, {1}),
    ('samsungtvbasic', 'ST', 'not seen', {0}, {0: 'for 3 days', 1: 'On'}, {1}),
]
PHRASE = {'remote control': {'any': 'remote control not allowed'}, 'not seen': {'any': 'not seen for 3 days'}}


def report(nodes, text, number):
    """The daily report: each TV's status and software version."""
    parts = []
    for n in nodes:
        if n.id not in ('samsungtv', 'samsungtvbasic'):
            continue
        st = 'On' if number(n, 'ST') == 1 else 'Off'
        ver = text(n, 'GV2') if n.id == 'samsungtv' else None
        parts.append('%s: %s%s' % (n.name, st, (', software %s' % ver) if ver and ver != 'None' else ''))
    return 'Samsung TVs. ' + '. '.join(parts) if parts else ''
