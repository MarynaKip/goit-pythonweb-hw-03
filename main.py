import mimetypes
import pathlib
import json
import urllib.parse
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
from jinja2 import Environment, FileSystemLoader


BASE_DIR = pathlib.Path(__file__).parent
TEMPLATES_DIR = BASE_DIR
STORAGE_DIR = BASE_DIR / "storage"
STORAGE_DIR.mkdir(exist_ok=True)
DATA_FILE = STORAGE_DIR / "data.json"

env = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)))


class HttpHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        """Обробка форми з message.html"""
        length = int(self.headers['Content-Length'])
        data = self.rfile.read(length)
        data_parse = urllib.parse.unquote_plus(data.decode())
        data_dict = {key: value for key, value in [el.split('=') for el in data_parse.split('&')]}

        if DATA_FILE.exists():
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                storage = json.load(f)
        else:
            storage = {}

        storage[str(datetime.now())] = data_dict

        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(storage, f, ensure_ascii=False, indent=2)

        self.send_response(302)
        self.send_header('Location', '/')
        self.end_headers()

    def do_GET(self):
        pr_url = urllib.parse.urlparse(self.path)

        if pr_url.path == '/':
            self.send_html_file('index.html')
        elif pr_url.path == '/message.html':
            self.send_html_file('message.html')
        elif pr_url.path == '/read':
            self.render_messages()
        else:
            file_path = BASE_DIR / pr_url.path[1:]
            if file_path.exists():
                self.send_static(file_path)
            else:
                self.send_html_file('error.html', 404)

    def render_messages(self):
        """Генеруємо сторінку з повідомленнями"""
        if DATA_FILE.exists():
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                storage = json.load(f)
        else:
            storage = {}

        template = env.get_template("read.html")
        html = template.render(messages=storage)

        self.send_response(200)
        self.send_header("Content-type", "text/html")
        self.end_headers()
        self.wfile.write(html.encode("utf-8"))

    def send_html_file(self, filename, status=200):
        self.send_response(status)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        with open(filename, 'rb') as fd:
            self.wfile.write(fd.read())

    def send_static(self, filepath):
        self.send_response(200)
        mt, _ = mimetypes.guess_type(str(filepath))
        if mt:
            self.send_header("Content-type", mt)
        else:
            self.send_header("Content-type", "application/octet-stream")
        self.end_headers()
        with open(filepath, "rb") as file:
            self.wfile.write(file.read())


def run(server_class=HTTPServer, handler_class=HttpHandler):
    server_address = ('', 3001)
    http = server_class(server_address, handler_class)
    try:
        print("Server started at http://127.0.0.1:3001")
        http.serve_forever()
    except KeyboardInterrupt:
        http.server_close()


if __name__ == '__main__':
    run()
