from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
import json
import os

class TodoHandler(BaseHTTPRequestHandler):
    tasks = []
    next_id = 1
    file_name = "tasks.txt"

    def __init__(self, *args, **kwargs):
        if not self.tasks:
            self.load_tasks()
        super().__init__(*args, **kwargs)

    @classmethod
    def load_tasks(cls):
        if os.path.exists(cls.file_name):
            try:
                with open(cls.file_name, 'r', encoding='cp1251') as f:
                    data = f.read()
                    if data:
                        cls.tasks = json.loads(data)
                        if cls.tasks:
                            cls.next_id = max(task['id'] for task in cls.tasks) + 1
            except:
                try:
                    with open(cls.file_name, 'r', encoding='utf-8') as f:
                        data = f.read()
                        if data:
                            cls.tasks = json.loads(data)
                            if cls.tasks:
                                cls.next_id = max(task['id'] for task in cls.tasks) + 1
                except:
                    cls.tasks = []
        else:
            cls.tasks = []

    @classmethod
    def save_tasks(cls):
        try:
            with open(cls.file_name, 'w', encoding='cp1251') as f:
                json.dump(cls.tasks, f, ensure_ascii=False, indent=2)
        except:
            pass

    def _read_json_body(self):
        content_length = int(self.headers.get('Content-Length', 0))
        if content_length == 0:
            return None

        raw_data = self.rfile.read(content_length)
        try:
            return json.loads(raw_data.decode('cp1251'))
        except:
            try:
                return json.loads(raw_data.decode('utf-8'))
            except:
                return None

    def _send_response(self, status_code, body=None, content_type='application/json'):
        self.send_response(status_code)
        self.send_header('Content-Type', content_type)
        self.send_header('Access-Control-Allow-Origin', '*')

        if body is not None:
            if content_type == 'application/json':
                body_str = json.dumps(body, ensure_ascii=False)
            else:
                body_str = body

            body_bytes = body_str.encode('cp1251')
            self.send_header('Content-Length', str(len(body_bytes)))
            self.end_headers()
            self.wfile.write(body_bytes)
        else:
            self.send_header('Content-Length', '0')
            self.end_headers()

    def do_GET(self):
        parsed_path = urlparse(self.path)

        if parsed_path.path == '/':
            html = """
            <html>
            <head><title>Todo Server</title><meta charset="windows-1251"></head>
            <body>
                <h1>Сервер задач</h1>
                <p>Всего задач: {count}</p>
                <p><a href="/tasks">Список задач (JSON)</a></p>
                <p><a href="/tasks-html">Красивый список (HTML)</a></p>
            </body>
            </html>
            """.format(count=len(self.tasks))

            self._send_response(200, html, 'text/html')

        elif parsed_path.path == '/tasks':
            self._send_response(200, self.tasks)

        elif parsed_path.path == '/tasks-html':
            html = """
            <html>
            <head><title>Задачи</title><meta charset="windows-1251">
            <style>
                body { font-family: Arial; padding: 20px; }
                .task { background: #f5f5f5; padding: 10px; margin: 10px 0; }
                .done { background: #e0ffe0; }
                .high { border-left: 5px solid red; }
                .normal { border-left: 5px solid blue; }
                .low { border-left: 5px solid gray; }
            </style></head>
            <body>
                <h1>Список задач</h1>
                <p><a href="/">На главную</a></p>
            """

            if self.tasks:
                for task in self.tasks:
                    status = "Выполнена" if task['isDone'] else "В процессе"
                    html += f"""
                    <div class="task {task['priority']} {'done' if task['isDone'] else ''}">
                        <h3>{task['title']}</h3>
                        <p>ID: {task['id']} | Приоритет: {task['priority']} | Статус: {status}</p>
                    </div>
                    """
            else:
                html += "<p>Задач пока нет</p>"

            html += "</body></html>"
            self._send_response(200, html, 'text/html')

        else:
            self._send_response(404, {'error': 'Not Found'})

    def do_POST(self):
        parsed_path = urlparse(self.path)
        path_parts = parsed_path.path.strip('/').split('/')

        if parsed_path.path == '/tasks':
            data = self._read_json_body()

            if not data or 'title' not in data:
                self._send_response(400, {'error': 'Title is required'})
                return

            title = data.get('title', '').strip()
            priority = data.get('priority', 'normal').lower()

            if not title:
                self._send_response(400, {'error': 'Title cannot be empty'})
                return

            if priority not in ['low', 'normal', 'high']:
                priority = 'normal'

            task = {
                'id': self.next_id,
                'title': title,
                'priority': priority,
                'isDone': False
            }

            self.tasks.append(task)
            self.next_id += 1
            self.save_tasks()

            self._send_response(201, task)

        elif len(path_parts) >= 3 and path_parts[-1] == 'complete':
            try:
                task_id = int(path_parts[-2])

                task_found = False
                for task in self.tasks:
                    if task['id'] == task_id:
                        task['isDone'] = True
                        task_found = True
                        break

                if task_found:
                    self.save_tasks()
                    self._send_response(200)
                else:
                    self._send_response(404, {'error': 'Task not found'})

            except ValueError:
                self._send_response(400, {'error': 'Invalid task ID'})

        else:
            self._send_response(404, {'error': 'Not Found'})

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def log_message(self, format, *args):
        print(f"[{self.log_date_time_string()}] {args[0]} {args[1]} {args[2]}")

def run_server(host='127.0.0.1', port=8080):
    TodoHandler.load_tasks()

    server_address = (host, port)
    httpd = HTTPServer(server_address, TodoHandler)

    print(f"Сервер запущен на http://{host}:{port}")
    print(f"Загружено задач: {len(TodoHandler.tasks)}")

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("Остановка сервера...")
        httpd.server_close()
    except Exception as e:
        print(f"Ошибка сервера: {e}")

if __name__ == '__main__':
    run_server(port=8080)