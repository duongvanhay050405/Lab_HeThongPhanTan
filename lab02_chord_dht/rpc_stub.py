"""RPC client-server stub tối giản: marshaling nhị phân qua TCP và tra cứu tên."""
import json, socket, struct, threading

REGISTRY = {}                                       # tên dịch vụ -> (host, port)

def send(sock, obj):
    body = json.dumps(obj).encode()
    sock.sendall(struct.pack("!I", len(body)) + body)   # marshaling: 4 byte độ dài + JSON
    return len(body) + 4

def recv(sock):
    def exact(n):
        buf = b""
        while len(buf) < n:
            part = sock.recv(n - len(buf))
            if not part: raise ConnectionError("mất kết nối")
            buf += part
        return buf
    return json.loads(exact(struct.unpack("!I", exact(4))[0]))

def add(a, b): return a + b
PROCEDURES = {"add": add}

def serve(listener):                                # server stub: unmarshal, gọi hàm, trả kết quả
    conn, _ = listener.accept()
    with conn:
        req = recv(conn)
        print(f"  [SERVER STUB] unmarshal id={req['id']} {req['method']}{tuple(req['params'])}")
        send(conn, {"id": req["id"], "result": PROCEDURES[req["method"]](*req["params"])})

def call(service, method, *params):                 # client stub
    address = REGISTRY[service]
    print(f"  [NAMING] '{service}' -> {address[0]}:{address[1]}")
    with socket.create_connection(address, 2) as s:
        print(f"  [CLIENT STUB] marshal {method}{params}, gửi đi", flush=True)
        send(s, {"id": 1, "method": method, "params": params})
        reply = recv(s)
        print(f"  [CLIENT STUB] nhận reply id={reply['id']} result={reply['result']}")
        return reply["result"]

def demo():
    print("=== RPC stub ===")
    with socket.create_server(("127.0.0.1", 0)) as listener:
        REGISTRY["may-tinh"] = listener.getsockname()[:2]
        t = threading.Thread(target=serve, args=(listener,))
        t.start()
        assert call("may-tinh", "add", 2, 3) == 5
        t.join()
    print("RPC end-to-end: PASS\n")

if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    demo()
