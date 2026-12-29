import udi_interface

import tv_core

LOGGER = udi_interface.LOGGER


class TvModern(udi_interface.Node):
    id = 'samsungtv'
    drivers = [{'driver': 'ST', 'value': 0, 'uom': 25, 'name': 'Status'},
               {'driver': 'GV1', 'value': 0, 'uom': 25, 'name': 'Remote Control'},
               {'driver': 'GV2', 'value': 0, 'uom': 25, 'name': 'Software Version'}]

    def __init__(self, polyglot, primary, address, name, mgr, ident):
        super().__init__(polyglot, primary, address, name)
        self.mgr = mgr
        self.ident = ident

    def connect(self, command=None):
        tv_core.background(tv_core.connect, self.mgr, self.ident)

    def don(self, command=None):
        tv_core.background(tv_core.power, self.mgr, self.ident, True)

    def dof(self, command=None):
        tv_core.background(tv_core.power, self.mgr, self.ident, False)

    def volup(self, command=None):
        tv_core.background(tv_core.key, self.mgr, self.ident, 'KEY_VOLUP')

    def voldn(self, command=None):
        tv_core.background(tv_core.key, self.mgr, self.ident, 'KEY_VOLDOWN')

    def mute(self, command=None):
        tv_core.background(tv_core.key, self.mgr, self.ident, 'KEY_MUTE')

    def source(self, command=None):
        tv_core.background(tv_core.key, self.mgr, self.ident, 'KEY_SOURCE')

    def home(self, command=None):
        tv_core.background(tv_core.key, self.mgr, self.ident, 'KEY_HOME')

    def hdmi(self, command=None):
        try:
            number = int(float((command or {}).get('value') or 1))
        except (TypeError, ValueError):
            number = 1
        tv_core.background(tv_core.key, self.mgr, self.ident, 'KEY_HDMI%d' % max(1, min(4, number)))

    commands = {'CONNECT': connect, 'DON': don, 'DOF': dof, 'VOLUP': volup, 'VOLDN': voldn,
                'MUTE': mute, 'SOURCE': source, 'HOME': home, 'HDMI': hdmi}


class TvBasic(udi_interface.Node):
    """A TV without the newer remote connection (about 2015 and older): status only."""
    id = 'samsungtvbasic'
    drivers = [{'driver': 'ST', 'value': 0, 'uom': 25, 'name': 'Status'}]

    def __init__(self, polyglot, primary, address, name, mgr, ident):
        super().__init__(polyglot, primary, address, name)
        self.mgr = mgr
        self.ident = ident

    def setDriver(self, driver, value, *args, **kwargs):
        # an older TV has no Remote Control value
        if driver == 'ST':
            super().setDriver(driver, value, *args, **kwargs)

    commands = {}


def TvNode(polyglot, primary, address, name, mgr, ident):
    """Pick the node type. What the TV said is remembered, so a TV that is off keeps its type."""
    tv = mgr.tvs.get(ident, {})
    answer = tv_core.check(mgr, ident)
    if answer:
        tv['basic'] = str(answer.get('TokenAuthSupport', '')).lower() != 'true'
        tv_core.save(mgr)
    kind = TvBasic if tv.get('basic') else TvModern
    return kind(polyglot, primary, address, name, mgr, ident)
