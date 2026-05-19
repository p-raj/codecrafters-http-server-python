import socket  # noqa: F401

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

    print(req, headers)
    _process_headers(headers)
    return _process_req(req)

def _process_req(req: str):
    req = req.split(" ")
    print("<_process_req> | ", req)
    if req[0] == "GET":
        if req[1] == "/":
            return get_ok_status()
        elif req[1].startswith("/echo"):
            return get_echo_status(req[1])
        else:
            return get_missing_status()

def _process_headers(headers: list):
    print("<_process_headers> | ", headers)


####################
# Response Utils
####################
def get_echo_status(uri: str) -> str:
    echo = uri.split("/")[-1]
    headers = ["Content-Type: text/plain", f"Content-Length: {len(echo)}"]
    body = echo
    return _build_response([get_ok_status(headers), body])

def get_missing_status(headers: list = [""]) -> str:
    return _build_response(["HTTP/1.1 404 Not Found", headers])


def get_ok_status(headers: list = [""]) -> str:
    return _build_response(["HTTP/1.1 200 OK", headers])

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
def main():
    # You can use print statements as follows for debugging, they'll be visible when running tests.
    print("Logs from your program will appear here!")

    # TODO: Uncomment the code below to pass the first stage
    #
    server_socket = socket.create_server(("localhost", 4221), reuse_port=True)
    conn, addr = server_socket.accept() # wait for client
    with conn:
        while True:
            print(f"Connected by {addr}")
            data = conn.recv(1024)
            if not data:
                break
            conn.sendall(process_request(data).encode())

####################
# Main
####################
if __name__ == "__main__":
    main()
