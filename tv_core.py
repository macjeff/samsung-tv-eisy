"""Samsung TV work: local search, state, and the TV's own websocket remote (port 8002). Standard library only."""
import base64
import html
import json
import os
import socket
import ssl
import struct
import threading
import time
import types
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import udi_interface

LOGGER = udi_interface.LOGGER


def load_json(path, default):
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save(mgr):
    path = os.path.join(mgr.dir, 'tvs.json')
    with mgr.filelock:
        fd = os.open(path + '.tmp', os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(mgr.tvs, f)
        os.replace(path + '.tmp', path)


def background(fn, *args):
    def run():
        try:
            fn(*args)
        except Exception as ex:
            LOGGER.error('Samsung TV task failed: %s', ex)
    threading.Thread(target=run, daemon=True).start()


def begin(controller, persist_dir, params):
    return types.SimpleNamespace(
        ctl=controller, poly=controller.poly, dir=persist_dir, params=dict(params or {}),
        tvs=load_json(os.path.join(persist_dir, 'tvs.json'), {}), nodes={}, misses={}, searched=0.0,
        filelock=threading.Lock(), synclock=threading.Lock(), searchlock=threading.Lock(), tvlocks={})


def info(ip, timeout=3):
    try:
        with urllib.request.urlopen('http://%s:8001/api/v2/' % ip, timeout=timeout) as r:
            d = json.loads(r.read().decode('utf-8', 'replace'))['device']
    except (OSError, ValueError, KeyError):
        return None
    if 'samsung' not in str(d.get('type', '')).lower():
        return None
    return d


def ssdp():
    found = set()
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.settimeout(1)
        for st in ('urn:samsung.com:device:RemoteControlReceiver:1', 'ssdp:all'):
            msg = ('M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: "ssdp:discover"\r\n'
                   'MX: 2\r\nST: %s\r\n\r\n' % st).encode()
            s.sendto(msg, ('239.255.255.250', 1900))
            s.sendto(msg, ('239.255.255.250', 1900))
            end = time.time() + 4
            while time.time() < end:
                try:
                    _data, addr = s.recvfrom(4096)
                except socket.timeout:
                    continue
                found.add(addr[0])
    except OSError as ex:
        LOGGER.error('Samsung TV search failed: %s', ex)
    finally:
        s.close()
    return found


def search(mgr):
    if not mgr.searchlock.acquire(blocking=False):
        return
    try:
        mgr.searched = time.time()
        ips = ssdp() | set(t.get('ip') for t in mgr.tvs.values() if t.get('ip'))
        with ThreadPoolExecutor(16) as pool:
            results = list(pool.map(lambda ip: (ip, info(ip)), ips))
        for ip, d in results:
            if not d:
                continue
            ident = str(d.get('duid') or d.get('id') or '').replace('uuid:', '')
            if not ident:
                continue
            tv = mgr.tvs.setdefault(ident, {})
            tv.update(ip=ip, netname=html.unescape(str(d.get('name') or 'Samsung TV')),
                      model=d.get('modelName', ''), mac=d.get('wifiMac', tv.get('mac', '')))
        save(mgr)
        mgr.ctl.setDriver('GV1', len(mgr.tvs))
        add_settings(mgr)
    finally:
        mgr.searchlock.release()


def setting(tv, ident):
    return 'Name for %s [%s]' % (tv.get('netname', 'TV').replace('"', ' inch'), ident[-4:])


def add_settings(mgr):
    have = [k.rsplit('[', 1)[-1] for k in mgr.params if k.startswith('Name for ')]
    missing = {setting(tv, i): '' for i, tv in mgr.tvs.items() if i[-4:] + ']' not in have}
    if not missing:
        return
    mgr.params.update(missing)
    udi_interface.Custom(mgr.poly, 'customparams').load(dict(mgr.params), True)


def wanted_name(mgr, ident):
    for k, v in mgr.params.items():
        if k.startswith('Name for ') and k.endswith('[%s]' % ident[-4:]):
            return str(v or '').strip()
    return ''


def params(mgr, values):
    mgr.params = dict(values)
    background(sync, mgr)


def sync(mgr):
    from tv_node import TvNode
    with mgr.synclock:
        flagfile = os.path.join(mgr.dir, 'dev_node_refresh.json')
        flag = load_json(flagfile, {}).get('node_refresh', 1)
        for ident in list(mgr.tvs):
            name = wanted_name(mgr, ident)
            address = mgr.poly.getValidAddress('tv' + ident.replace('-', '')[-10:].lower())
            node = mgr.nodes.get(ident)
            if flag == 0 or not name:
                if mgr.poly.getNode(address) or (flag == 0):
                    mgr.poly.delNode(address)
                mgr.nodes.pop(ident, None)
                continue
            name = mgr.poly.getValidName(name)
            if node is None or node.name != name:
                node = TvNode(mgr.poly, mgr.ctl.address, address, name, mgr, ident)
                mgr.poly.addNode(node, rename=True)
                mgr.nodes[ident] = node
                time.sleep(2)
                node.setDriver('GV1', 1 if mgr.tvs[ident].get('token') else 0)
        if flag in (0, 2):
            with open(flagfile, 'w', encoding='utf-8') as f:
                json.dump({'node_refresh': 2 if flag == 0 else 1}, f)
    poll(mgr)


def check(mgr, ident):
    tv = mgr.tvs.get(ident) or {}
    d = info(tv['ip'], 4) if tv.get('ip') else None
    if d and ident not in str(d.get('duid') or d.get('id') or ''):
        d = None
    return d


def version_seen(mgr, ident, node, d):
    """Show the software version when the TV gives a real one; a changed one sends an alert."""
    v = str(d.get('firmwareVersion') or d.get('FirmwareVersion') or '').strip()
    seen = mgr.__dict__.setdefault('versions', {})
    if not v or v.lower() in ('unknown', 'none', 'n/a') or seen.get(ident) == v:
        return
    seen[ident] = v
    try:
        if node.id == 'samsungtv':
            import wordbook
            wordbook.show(node, 'GV2', 'tv_version', v)
        import tv_alerts
        tv_alerts.updated(mgr.ctl, ident, node.name, v)
    except Exception as ex:
        LOGGER.warning('Samsung TV version failed: %s', ex)


def poll(mgr):
    def one(item):
        ident, node = item
        d = check(mgr, ident)
        if d:
            version_seen(mgr, ident, node, d)
        if d and str(d.get('PowerState', 'on')).lower() == 'on':
            mgr.misses[ident] = 0
            node.setDriver('ST', 1)
        elif d:
            mgr.misses[ident] = 0
            node.setDriver('ST', 0)
        else:
            mgr.misses[ident] = mgr.misses.get(ident, 0) + 1
            if mgr.misses[ident] >= 2:
                node.setDriver('ST', 0)
    items = list(mgr.nodes.items())
    if items:
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(one, items))


def frame_send(sock, text):
    data = text.encode()
    mask = os.urandom(4)
    n = len(data)
    head = bytes([0x81, 0x80 | n]) if n < 126 else bytes([0x81, 0x80 | 126]) + struct.pack('>H', n)
    sock.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))


def read_event(sock, buf):
    def need(count):
        while len(buf) < count:
            chunk = sock.recv(4096)
            if not chunk:
                raise OSError('the TV closed the connection')
            buf.extend(chunk)
        out = bytes(buf[:count])
        del buf[:count]
        return out
    while True:
        head = need(2)
        n = head[1] & 127
        if n == 126:
            n = struct.unpack('>H', need(2))[0]
        elif n == 127:
            n = struct.unpack('>Q', need(8))[0]
        data = need(n)
        if head[0] & 15 == 1:
            return json.loads(data.decode('utf-8', 'replace'))


def remote(mgr, ident, keys, wait):
    """Open the TV's remote channel, press keys, close. The TV's key is kept in persist/ and never logged."""
    tv = mgr.tvs[ident]
    node = mgr.nodes.get(ident)
    label = str(mgr.params.get('remote_name') or 'eisy')
    path = '/api/v2/channels/samsung.remote.control?name=' + base64.b64encode(label.encode()).decode()
    if tv.get('token'):
        path += '&token=' + str(tv['token'])
    ctx = ssl.create_default_context()
    # the TV uses its own self-signed certificate on the home network
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    with mgr.tvlocks.setdefault(ident, threading.Lock()):
        with ctx.wrap_socket(socket.create_connection((tv['ip'], 8002), 5)) as sock:
            sock.settimeout(wait)
            sock.sendall(('GET %s HTTP/1.1\r\nHost: %s:8002\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n'
                          'Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n'
                          % (path, tv['ip'], base64.b64encode(os.urandom(16)).decode())).encode())
            buf = bytearray()
            while b'\r\n\r\n' not in buf:
                chunk = sock.recv(1024)
                if not chunk:
                    raise OSError('the TV closed the connection')
                buf.extend(chunk)
            del buf[:buf.index(b'\r\n\r\n') + 4]
            event = read_event(sock, buf)
            name = event.get('event')
            if name != 'ms.channel.connect':
                if node:
                    node.setDriver('GV1', 3)
                LOGGER.warning('Samsung TV %s did not allow the connection (%s)', tv.get('netname'), name)
                return False
            token = (event.get('data') or {}).get('token')
            if token:
                tv['token'] = str(token)
                save(mgr)
            if node:
                node.setDriver('GV1', 1)
            for k in keys:
                frame_send(sock, json.dumps({'method': 'ms.remote.control', 'params': {
                    'Cmd': 'Click', 'DataOfCmd': k, 'Option': 'false', 'TypeOfRemote': 'SendRemoteKey'}}))
                time.sleep(0.6)
    return True


def connect(mgr, ident):
    node = mgr.nodes.get(ident)
    if node:
        node.setDriver('GV1', 2)
    try:
        remote(mgr, ident, [], 45)
    except OSError as ex:
        if node:
            node.setDriver('GV1', 3)
        LOGGER.warning('Samsung TV connect failed: %s', ex)


def key(mgr, ident, name):
    if not mgr.tvs.get(ident, {}).get('token'):
        LOGGER.warning('Samsung TV: press Connect and Allow on the TV before using %s', name)
        return
    try:
        remote(mgr, ident, [name], 8)
    except OSError as ex:
        LOGGER.warning('Samsung TV: %s not sent, the TV did not answer: %s', name, ex)


def wake(mac):
    raw = bytes.fromhex(str(mac).replace(':', '').replace('-', ''))
    if len(raw) != 6:
        return
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        for _ in range(3):
            s.sendto(b'\xff' * 6 + raw * 16, ('255.255.255.255', 9))
            time.sleep(0.2)


def power(mgr, ident, on):
    d = check(mgr, ident)
    is_on = bool(d) and str(d.get('PowerState', 'on')).lower() == 'on'
    if on and not is_on:
        try:
            wake(mgr.tvs[ident].get('mac', ''))
        except (ValueError, OSError) as ex:
            LOGGER.warning('Samsung TV wake failed: %s', ex)
        if d:
            key(mgr, ident, 'KEY_POWER')
    elif not on and is_on:
        key(mgr, ident, 'KEY_POWER')
    time.sleep(8)
    poll(mgr)
