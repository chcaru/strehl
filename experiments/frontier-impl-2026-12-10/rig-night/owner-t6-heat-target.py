"""Set the owner's thermostat to Heat with a given target (10 to 23 C here), through the owner's own pairing and
script (t6_local.py is imported from its folder; the pairing stays in its protected file and is never printed,
copied or written). Prints one JSON line of the reading afterwards (mode, target, state, indoor), nothing else.

    <homekit-venv python> -I -B owner-t6-heat-target.py <target_c>

Installed copy: %LOCALAPPDATA%\\Strehl\\hold-programs\\t6-heat-target.py (run by heating-hold.py).
"""
import asyncio
import json
import socket
import sys

T6_DIR = r'C:\Users\chris\Documents\Codex\2026-11-25\ar\work'
sys.path.insert(0, T6_DIR)
import t6_local as t6  # noqa: E402


async def set_heat_target(target_c):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as route:
        route.connect((t6.IP, 5353))
        interface = route.getsockname()[0]
    async with t6.AsyncZeroconf(interfaces=[interface], ip_version=t6.IPVersion.V4Only) as zc:
        browser = t6.AsyncServiceBrowser(zc.zeroconf, t6.HAP_TYPE_TCP, listener=t6.ZeroconfServiceListener())
        try:
            async with t6.IpController(t6.CharacteristicCacheMemory(), zc) as controller:
                data = json.loads(t6.protect(t6.STATE.read_bytes(), decrypt=True))
                if data['AccessoryPairingID'].lower() != t6.DEVICE_ID:
                    raise RuntimeError('The saved pairing belongs to a different accessory')
                pairing = controller.load_pairing('t6', data)
                try:
                    keys = {}
                    for accessory in await asyncio.wait_for(pairing.list_accessories_and_characteristics(), timeout=12):
                        for service in accessory['services']:
                            if service['type'] != t6.ServicesTypes.THERMOSTAT:
                                continue
                            for char in service['characteristics']:
                                if char['type'] in (t6.C.HEATING_COOLING_TARGET, t6.C.TEMPERATURE_TARGET, t6.C.HEATING_COOLING_CURRENT,
                                                    t6.C.TEMPERATURE_CURRENT):
                                    keys[char['type']] = (accessory['aid'], char['iid'])
                    mode_key, target_key = keys[t6.C.HEATING_COOLING_TARGET], keys[t6.C.TEMPERATURE_TARGET]
                    async with asyncio.timeout(15):
                        r = await pairing.put_characteristics([(*mode_key, int(t6.Mode.HEAT)), (*target_key, float(target_c))])
                        bad = {k: v for k, v in (r or {}).items() if v.get('status', 0)}
                        if bad:
                            raise RuntimeError('the thermostat refused the write')
                    await asyncio.sleep(1.0)
                    got = await pairing.get_characteristics(list(keys.values()))
                    out = {
                        'selected_mode': got.get(mode_key, {}).get('value'),
                        'target_c': got.get(target_key, {}).get('value'),
                        'equipment_state': got.get(keys[t6.C.HEATING_COOLING_CURRENT], {}).get('value'),
                        'indoor_c': got.get(keys[t6.C.TEMPERATURE_CURRENT], {}).get('value'),
                    }
                    print(json.dumps(out), flush=True)
                    return 0 if out['selected_mode'] == 1 and abs(float(out['target_c']) - float(target_c)) < 0.3 else 4
                finally:
                    await pairing.close()
        finally:
            await browser.async_cancel()


if __name__ == '__main__':
    target = float(sys.argv[1])
    if not 10.0 <= target <= 23.0:
        raise SystemExit('target out of the allowed 10 to 23 C')
    sys.exit(asyncio.run(set_heat_target(target)))
