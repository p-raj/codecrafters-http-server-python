import socket  # noqa: F401

CRLF = "\r\n"

####################
# Response Utils
####################
def get_status() -> str:
    return _build_response(["HTTP/1.1 200 OK", [""]])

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
        print(f"Connected by {addr}")
        data = conn.recv(1024)
        print(data)
        conn.sendall(get_status().encode())

####################
# Main
####################
if __name__ == "__main__":
    main()
