import socket  # noqa: F401
import threading
import argparse
from pathlib import Path
import os
import gzip
from typing import TypedDict

CRLF = "\r\n"


class HttpResponse(TypedDict):
    status: str
    headers: list[str]
    body: str | bytes

####################
# Request Utils
####################
def process_request(data: bytes, work_dir: str | None):
    data = data.decode()
    data = data.split(CRLF)
    req = data[0]
    headers = []
    for h in data[1:]:
        if h == "":
            break
        headers.append(h)
    body = data[-1]

    return _process_req(req, headers, work_dir, body)

def _process_req(req: str, headers: list, work_dir: str | None, body: str | None):
    req = req.split(" ")
    print("<_process_req> | ", req)
    _process_headers(headers)
    if req[0] == "GET":
        if req[1] == "/":
            return get_ok_status(headers)
        elif req[1].startswith("/echo"):
            return get_echo_status(req[1], headers)
        elif req[1].startswith("/user-agent"):
            return get_user_agent_status(req[1], headers)
        elif req[1].startswith("/files"):
            return get_file_status(req[1], headers, work_dir)
        else:
            return get_missing_status(headers)
    elif req[0] == "POST":
        if req[1].startswith("/files"):
            return post_file_status(req[1], headers, work_dir, body)
        else:
            return get_missing_status(headers)
def _process_headers(headers: list):
    print("<_process_headers> | ", headers)


####################
# Response Utils
####################
def _should_close(request_headers: list):
    _UA = "Connection: close"
    for h in request_headers:
        if h.startswith(_UA):
            return [h]
    return []

def _compression(request_headers: list) -> str | None:
    _UA = "Accept-Encoding: "
    compression = None
    for h in request_headers:
        if h.startswith(_UA):
            if "gzip" in h.split(_UA)[-1]:
                compression = "gzip"
                break
    return compression

def process_body(body: str, request_headers: list):
    cmprs = _compression(request_headers)
    close = _should_close(request_headers)
    if not cmprs:
        return body, [f"Content-Length: {len(body)}", *close]
    elif cmprs == "gzip":
        body = gzip.compress(body.encode('utf-8'))
        return body, [f"Content-Length: {len(body)}", f"Content-Encoding: {cmprs}", *close]

def post_file_status(uri: str, request_headers: list, work_dir: str, body: str) -> HttpResponse:
    def _work_dir(work_dir: str):
        path = Path(work_dir)
        # parents=True creates missing parent folders; exist_ok=True prevents errors if it exists
        path.mkdir(parents=True, exist_ok=True)
        return path.resolve()

    def _file(file_path, content):
        path = Path(file_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch(exist_ok=True)
        path.write_text(content)
        return path.resolve()

    _URI = "/files/"
    requested_file = uri.split(_URI)[-1]
    target_dir = _work_dir(work_dir)
    _file(
        os.path.join(target_dir, requested_file),
        content=body
    )
    return {
        "status": "HTTP/1.1 201 Created",
        "headers": [],
        "body": "",
    }

def get_file_status(uri: str, request_headers: list, work_dir: str | None) -> HttpResponse:
    def _validate_file(target_directory, requested_filename):
        base_dir = Path(target_directory).resolve()
        # Resolve eliminates symlinks and structural ".." tricks automatically
        target_file = (base_dir / requested_filename).resolve()
        
        # Check if target file is a child of the base directory
        if base_dir not in target_file.parents and base_dir != target_file:
            print("[SECURITY ALERT] Unauthorized access blocked.")
            return None
            
        # Check existence and type using primitives
        if target_file.exists() and target_file.is_file():
            return target_file
        return None

    _URI = "/files/"
    requested_file = uri.split(_URI)[-1]
    if not work_dir or not _validate_file(work_dir, requested_file):
        return get_missing_status(request_headers)
    file_path = _validate_file(work_dir, requested_file)
    response_body = ""
    with open(file_path, "r") as f:
        response_body = f.read()
    response_body, proc_headers = process_body(response_body, request_headers)
    response_headers = ["Content-Type: application/octet-stream", *proc_headers]
    return {
        "status": "HTTP/1.1 200 OK",
        "headers": response_headers,
        "body": response_body,
    }

def get_user_agent_status(uri: str, request_headers: list) -> HttpResponse:
    _UA = "User-Agent: "
    response_body = ""
    for h in request_headers:
        if h.startswith(_UA):
            response_body = h.split(_UA)[-1]
            break
    response_body, proc_headers = process_body(response_body, request_headers)
    response_headers = ["Content-Type: text/plain", *proc_headers]
    return {
        "status": "HTTP/1.1 200 OK",
        "headers": response_headers,
        "body": response_body,
    }

def get_echo_status(uri: str, request_headers: list) -> HttpResponse:
    response_body = uri.split("/")[-1]
    response_body, proc_headers = process_body(response_body, request_headers)
    response_headers = ["Content-Type: text/plain", *proc_headers]
    return {
        "status": "HTTP/1.1 200 OK",
        "headers": response_headers,
        "body": response_body,
    }

def get_missing_status(request_headers: list) -> HttpResponse:
    _, proc_headers = process_body("", request_headers)
    response_headers = [*proc_headers]
    return {
        "status": "HTTP/1.1 404 Not Found",
        "headers": response_headers,
        "body": "",
    }

def get_ok_status(request_headers: list) -> HttpResponse:
    _, proc_headers = process_body("", request_headers)
    return {
        "status": "HTTP/1.1 200 OK",
        "headers": [*proc_headers],
        "body": "",
    }

####################
# Socket
####################

def build_response(response_data: HttpResponse) -> tuple(bytes, bool):
    should_close = False
    response = f"{response_data['status']}{CRLF}"
    for h in response_data["headers"]:
        if h == "Connection: close":
            should_close = True
        response += f"{h}{CRLF}"
    response += f"{CRLF}"
    body = response_data["body"]
    if isinstance(body, str):
        body = body.encode("utf-8")
    return response.encode("utf-8") + body, should_close


def extract_request(data: bytes):
    header_end = data.find(b"\r\n\r\n")

    if header_end == -1:
        return None, data

    headers_part = data[:header_end].decode()

    content_length = 0

    for line in headers_part.split("\r\n"):
        if line.startswith("Content-Length:"):
            content_length = int(line.split(":")[1].strip())

    total_length = header_end + 4 + content_length

    if len(data) < total_length:
        return None, data

    request = data[:total_length]
    remaining = data[total_length:]

    return request, remaining

def handle_client(conn, addr, work_dir):
    buffer = b""
    with conn:
        while True:
            buffer += conn.recv(4096)
            while True:
                req, buffer = extract_request(buffer)
                if req is None:
                    break
                response_data = process_request(req, work_dir)
                response, should_close = build_response(response_data)
                conn.sendall(response)
                if should_close:
                    return


def main(directory: str | None = None):
    server_socket = socket.create_server(("localhost", 4221), reuse_port=True)
    try:
        while True:
            conn, addr = server_socket.accept() # wait for client
            client_thread = threading.Thread(
                target=handle_client,
                args=(conn, addr, directory)
            )
            client_thread.daemon = True
            client_thread.start()
    finally:
        server_socket.close()

####################
# Main
####################
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Low-level threaded file server.")
    
    # Define the --directory flag
    parser.add_argument(
        '--directory', 
        type=str, 
        required=False, 
        help="The absolute or relative path to the directory containing files to serve.",
        default=None,
    )
    
    # Parse the incoming CLI flags
    args = parser.parse_args()
    
    main(directory=args.directory)
