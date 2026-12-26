"""Sperre gegen externe Verbindungen für die Offline-Tests (T-02-17).

Erlaubt ist nur Loopback (127.0.0.0/8, ::1, localhost) und Unix-Sockets. Jeder Versuch, ein
anderes Ziel zu erreichen, wird aufgezeichnet und mit `NetworkBlocked` abgebrochen, bevor ein
Paket das Gerät verlässt. Die Sperre wirkt auf Modulebene (`socket.socket.connect`,
`connect_ex`, `getaddrinfo`) und damit für jeden Thread desselben Prozesses, auch für den
HTTP-Server der getesteten App. Für einen eigenen Prozess startet `offline_runner.py` dieselbe
Sperre vor dem Import der App.
"""
import ipaddress
import socket


class NetworkBlocked(OSError):
    """Raised instead of connecting to a non-loopback target."""


def is_loopback(host):
    if host in ("", "localhost", "localhost.localdomain"):
        return True
    if isinstance(host, bytes):
        host = host.decode("ascii", "ignore")
    try:
        return ipaddress.ip_address(host.split("%")[0]).is_loopback
    except ValueError:
        return False


class NetGuard:
    def __init__(self, log_path=None):
        self.blocked = []      # every refused target, as "host:port"
        self.allowed = []      # loopback targets that were let through
        self.log_path = log_path
        self._saved = None

    def _record_blocked(self, target):
        self.blocked.append(target)
        if self.log_path:
            with open(self.log_path, "a", encoding="utf-8") as fh:
                fh.write(target + "\n")

    def _check(self, address):
        if isinstance(address, (str, bytes)):  # AF_UNIX path
            return
        host = address[0]
        if is_loopback(host):
            self.allowed.append(f"{host}:{address[1]}")
            return
        target = f"{host}:{address[1]}"
        self._record_blocked(target)
        raise NetworkBlocked(f"Externe Verbindung gesperrt: {target}")

    def install(self):
        guard = self
        original = {"connect": socket.socket.connect, "connect_ex": socket.socket.connect_ex,
                    "getaddrinfo": socket.getaddrinfo}
        self._saved = original

        def connect(sock, address):
            guard._check(address)
            return original["connect"](sock, address)

        def connect_ex(sock, address):
            guard._check(address)
            return original["connect_ex"](sock, address)

        def getaddrinfo(host, port, *args, **kwargs):
            if host is not None and not is_loopback(host):
                target = f"{host}:{port}"
                guard._record_blocked(target)
                raise NetworkBlocked(f"Namensauflösung gesperrt: {target}")
            return original["getaddrinfo"](host, port, *args, **kwargs)

        socket.socket.connect = connect
        socket.socket.connect_ex = connect_ex
        socket.getaddrinfo = getaddrinfo
        return self

    def uninstall(self):
        if self._saved:
            socket.socket.connect = self._saved["connect"]
            socket.socket.connect_ex = self._saved["connect_ex"]
            socket.getaddrinfo = self._saved["getaddrinfo"]
            self._saved = None
