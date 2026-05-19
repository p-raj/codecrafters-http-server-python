import socket  # noqa: F401
import threading

CRLF = "\r\n"

####################
# Request Utils
####################
def process_request(data: bytes):
    data = data.decode()
    data = data.split(CRLF)
    req = data[0]
    headers = []
    for h in data[1:]:
        if h == "":
            break
        headers.append(h)

    return _process_req(req, headers)

def _process_req(req: str, headers: list):
    req = req.split(" ")
    print("<_process_req> | ", req)
    _process_headers(headers)
    if req[0] == "GET":
        if req[1] == "/":
            return get_ok_status()
        elif req[1].startswith("/echo"):
            return get_echo_status(req[1], headers)
        elif req[1].startswith("/user-agent"):
            return get_user_agent_status(req[1], headers)
        else:
            return get_missing_status()

def _process_headers(headers: list):
    print("<_process_headers> | ", headers)


####################
# Response Utils
####################
def get_user_agent_status(uri: str, request_headers: list) -> str:
    _UA = "User-Agent: "
    response_body = ""
    for h in request_headers:
        if h.startswith(_UA):
            response_body = h.split(_UA)[-1]
            break
    response_headers = ["Content-Type: text/plain", f"Content-Length: {len(response_body)}"]
    return _build_response([get_ok_status(response_headers), response_body])

def get_echo_status(uri: str, request_headers: list) -> str:
    response_body = uri.split("/")[-1]
    response_headers = ["Content-Type: text/plain", f"Content-Length: {len(response_body)}"]
    return _build_response([get_ok_status(response_headers), response_body])

def get_missing_status(response_headers: list = [""]) -> str:
    return _build_response(["HTTP/1.1 404 Not Found", response_headers])


def get_ok_status(response_headers: list = [""]) -> str:
    return _build_response(["HTTP/1.1 200 OK", response_headers])

def _build_response(arr):
    res = ""
    for r in arr:
        if isinstance(r, list):
            res += _build_response(r)
        else:
            res += f"{r}{CRLF}"
    return res

####################
# Socket
####################
def handle_client(conn, addr):
    with conn:
        while True:
            print(f"Connected by {addr}")
            data = conn.recv(1024)
            if not data:
                break
            conn.sendall(process_request(data).encode())


def main():
    server_socket = socket.create_server(("localhost", 4221), reuse_port=True)
    try:
        while True:
            conn, addr = server_socket.accept() # wait for client
            client_thread = threading.Thread(
                target=handle_client,
                args=(conn, addr)
            )
            client_thread.daemon = True
            client_thread.start()
            print(f"[ACTIVE CONNECTIONS] {threading.active_count() - 1}")
    finally:
        server_socket.close()

####################
# Main
####################
if __name__ == "__main__":
    main()
