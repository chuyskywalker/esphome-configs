import socket, struct, datetime

LISTEN_IP = '0.0.0.0'
LISTEN_PORT = 53
UPSTREAM_DNS = ('192.168.0.1', 53)

def log(msg):
    ts = datetime.datetime.now().strftime('%H:%M:%S.%f')[:-3]
    print(f"[{ts}] {msg}", flush=True)

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind((LISTEN_IP, LISTEN_PORT))
log(f"DNS proxy listening on {LISTEN_IP}:{LISTEN_PORT} (.local -> macOS Bonjour, others -> {UPSTREAM_DNS[0]})")

def parse_qname(data):
    labels, idx = [], 12
    while data[idx] != 0:
        length = data[idx]
        labels.append(data[idx+1:idx+1+length].decode())
        idx += length + 1
    return '.'.join(labels), idx + 5

QTYPE_NAMES = {1: 'A', 28: 'AAAA', 12: 'PTR', 33: 'SRV'}

while True:
    data, addr = sock.recvfrom(512)
    try:
        qname, qend = parse_qname(data)
        qtype = struct.unpack('!H', data[qend-4:qend-2])[0]
        qtype_str = QTYPE_NAMES.get(qtype, f"TYPE{qtype}")

        if qname.lower().endswith('.local'):
            if qtype == 1:  # A record (IPv4)
                try:
                    ip = socket.gethostbyname(qname)
                    #log(f"[mDNS] {addr[0]} asked {qtype_str} {qname} -> {ip}")
                    resp = data[:2] + b'\x81\x80\x00\x01\x00\x01\x00\x00\x00\x00' + data[12:qend]
                    resp += b'\xc0\x0c\x00\x01\x00\x01\x00\x00\x00\x3c\x00\x04' + socket.inet_aton(ip)
                    sock.sendto(resp, addr)
                except Exception as e:
                    #log(f"[mDNS] {addr[0]} asked {qtype_str} {qname} -> NXDOMAIN ({e})")
                    resp = data[:2] + b'\x81\x83\x00\x01\x00\x00\x00\x00\x00\x00' + data[12:qend]
                    sock.sendto(resp, addr)
            else:  # Immediately return NOERROR with 0 answers for AAAA (IPv6)
                #log(f"[mDNS] {addr[0]} asked {qtype_str} {qname} -> empty NOERROR (skipping IPv6 timeout)")
                resp = data[:2] + b'\x81\x80\x00\x01\x00\x00\x00\x00\x00\x00' + data[12:qend]
                sock.sendto(resp, addr)
            continue

        #log(f"[FWD]  {addr[0]} asked {qtype_str} {qname} -> forwarding to {UPSTREAM_DNS[0]}")
    except Exception as e:
        log(f"[ERR]  Failed to parse packet from {addr[0]}: {e}")

    # Forward non-.local queries to UniFi (192.168.0.1)
    up = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    up.settimeout(2.0)
    up.sendto(data, UPSTREAM_DNS)
    try:
        resp, _ = up.recvfrom(512)
        sock.sendto(resp, addr)
    except Exception as e:
        log(f"[ERR]  Upstream timeout/error from {UPSTREAM_DNS[0]}: {e}")
    finally:
        up.close()