"""Network discovery: mDNS service registration, UDP broadcast listener, and client-side discovery."""

import socket
import json
import time
import threading
from config.config import Config

try:
    from zeroconf import ServiceInfo, Zeroconf, ServiceBrowser
    ZEROCONF_AVAILABLE = True
except ImportError:
    print("zeroconf not installed — mDNS discovery disabled. Install: pip install zeroconf")
    ZEROCONF_AVAILABLE = False


# ---------------------------------------------------------------------------
#  Server-side: register mDNS + listen for UDP discovery broadcasts
# ---------------------------------------------------------------------------

class MDNSService:
    """Registers an MQTT service via mDNS so clients can find the broker."""

    def __init__(self):
        self.zeroconf = None
        self.service_info = None

    def start(self):
        if not ZEROCONF_AVAILABLE:
            return

        local_ip = Config.get_local_ip()
        if local_ip.startswith("127."):
            print("Skipping mDNS — loopback IP detected")
            return

        try:
            self.zeroconf = Zeroconf(interfaces=[local_ip])
            self.service_info = ServiceInfo(
                "_mqtt._tcp.local.",
                f"{Config.MDNS_NAME}._mqtt._tcp.local.",
                addresses=[socket.inet_aton(local_ip)],
                port=Config.MQTT_PORT,
                server=f"{Config.MDNS_NAME}.local.",
                properties={"type": "sensor_server", "protocol": "mqtt", "ip": local_ip},
            )
            self.zeroconf.register_service(self.service_info)
            print(f"mDNS registered: {Config.MDNS_NAME}.local:{Config.MQTT_PORT} on IP {local_ip}")
        except Exception as e:
            print(f"mDNS registration failed: {e}")

    def stop(self):
        if self.zeroconf and self.service_info:
            try:
                self.zeroconf.unregister_service(self.service_info)
                self.zeroconf.close()
            except Exception:
                pass


class UDPDiscoveryListener:
    """Listens for UDP broadcast discovery probes and replies with server info."""

    UDP_PORT = 9000
    PROBE_MSG = "DISCOVER_MY_SERVER"

    def __init__(self):
        self.socket = None
        self._running = False

    def start(self, is_running_flag=None):
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.socket.bind(('', self.UDP_PORT))
            self.socket.settimeout(1.0)
            self._running = True

            t = threading.Thread(target=self._loop, args=(is_running_flag,), daemon=True)
            t.start()
            print(f"UDP discovery listening on port {self.UDP_PORT}")
        except Exception as e:
            print(f"UDP discovery setup failed: {e}")

    def _loop(self, is_running_flag):
        while self._running and (is_running_flag is None or is_running_flag()):
            try:
                data, addr = self.socket.recvfrom(1024)
                if data.decode('utf-8').strip() == self.PROBE_MSG:
                    response = json.dumps({
                        "service": "my_server",
                        "ip": Config.get_local_ip(),
                        "port": Config.MQTT_PORT,
                    }).encode('utf-8')
                    self.socket.sendto(response, addr)
            except socket.timeout:
                continue
            except OSError:
                break
            except Exception as e:
                if self._running:
                    print(f"UDP listener error: {e}")

    def stop(self):
        self._running = False
        if self.socket:
            try:
                self.socket.close()
            except Exception:
                pass


# ---------------------------------------------------------------------------
#  Client-side: discover the server via mDNS or UDP fallback
# ---------------------------------------------------------------------------

class _MDNSListener:
    def __init__(self):
        self.result = None

    def remove_service(self, zc, stype, name):
        pass

    def add_service(self, zc, stype, name):
        info = zc.get_service_info(stype, name)
        if info and info.addresses:
            self.result = {"ip": socket.inet_ntoa(info.addresses[0]), "port": info.port}

    def update_service(self, zc, stype, name):
        pass


def discover_via_mdns(timeout=2.0):
    if not ZEROCONF_AVAILABLE:
        return None
    try:
        zc = Zeroconf()
        listener = _MDNSListener()
        ServiceBrowser(zc, "_mqtt._tcp.local.", listener)
        deadline = time.time() + timeout
        while time.time() < deadline:
            if listener.result:
                zc.close()
                return listener.result
            time.sleep(0.1)
        zc.close()
    except Exception:
        pass
    return None


def discover_via_udp(timeout=1.0, retries=2):
    broadcast_ip = "255.255.255.255"
    try:
        info = Config.get_network_info()
        if info.get("broadcast_ip"):
            broadcast_ip = info["broadcast_ip"]
    except Exception:
        pass

    targets = [broadcast_ip]
    if broadcast_ip != "255.255.255.255":
        targets.append("255.255.255.255")

    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.settimeout(timeout)
    except Exception:
        return None

    for attempt in range(retries + 1):
        for addr in targets:
            try:
                sock.sendto(b"DISCOVER_MY_SERVER", (addr, 9000))
            except Exception:
                pass

        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                sock.settimeout(max(0.01, deadline - time.time()))
                data, _ = sock.recvfrom(1024)
                resp = json.loads(data.decode('utf-8'))
                if resp.get("service") == "my_server":
                    sock.close()
                    return {"ip": resp["ip"], "port": resp["port"]}
            except socket.timeout:
                break
            except Exception:
                pass
        if attempt < retries:
            time.sleep(0.2)

    sock.close()
    return None


def discover_server():
    """Try mDNS first (2s), then fall back to UDP broadcast."""
    result = discover_via_mdns(timeout=2.0)
    if result:
        print(f"Found server via mDNS: {result['ip']}:{result['port']}")
        return result

    print("mDNS timeout — trying UDP broadcast...")
    result = discover_via_udp(timeout=1.0, retries=2)
    if result:
        print(f"Found server via UDP: {result['ip']}:{result['port']}")
        return result

    print("Server not found via mDNS or UDP.")
    return None


if __name__ == "__main__":
    server = discover_server()
    if server:
        print(f"Ready to connect: {server['ip']}:{server['port']}")
    else:
        print("Discovery failed. Check that the server is running.")
