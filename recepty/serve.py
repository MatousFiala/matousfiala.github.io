#!/usr/bin/env python3
"""Local server for the recipes page: serves this folder and accepts new comments.

    python3 recepty/serve.py        # then open http://localhost:8000/

Comments are appended to comments.md (one "## <recipe-id>" section per recipe).
The public site (GitHub Pages) is static, so comments can only be added locally.
"""
import datetime
import http.server
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
COMMENTS = os.path.join(HERE, 'comments.md')
PASSWORD = 'ratiborice'
HEADER = '# Komentáře k receptům\n\n<!-- Spravuje serve.py; formát: "## id-receptu", pod ním "- **Jméno** · datum — text". -->\n'


def add_comment(rid, name, text):
    name = re.sub(r'[\s*]+', ' ', name).strip()[:60] or 'Anonym'
    lines = [l.rstrip() for l in text.strip().splitlines()]
    body = '\n'.join(['- **%s** · %s — %s' % (name, datetime.date.today().isoformat(), lines[0])]
                     + ['  ' + l for l in lines[1:]])
    doc = open(COMMENTS, encoding='utf-8').read() if os.path.exists(COMMENTS) else HEADER
    m = re.search(r'^## %s[ \t]*\n' % re.escape(rid), doc, re.M)
    if m:  # insert at the end of the existing section
        nxt = re.compile(r'^## ', re.M).search(doc, m.end())
        end = nxt.start() if nxt else len(doc)
        doc = doc[:end].rstrip('\n') + '\n' + body + '\n' + ('\n' + doc[end:] if nxt else '')
    else:
        doc = doc.rstrip('\n') + '\n\n## %s\n\n%s\n' % (rid, body)
    with open(COMMENTS, 'w', encoding='utf-8') as f:
        f.write(doc)


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=HERE, **kw)

    def reply(self, code, msg):
        data = json.dumps({'ok': code == 200, 'message': msg}).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if self.path != '/comments':
            return self.reply(404, 'Not found')
        try:
            d = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))))
        except (ValueError, json.JSONDecodeError):
            return self.reply(400, 'Neplatný požadavek')
        if d.get('password') != PASSWORD:
            return self.reply(403, 'Špatné heslo')
        rid, text = str(d.get('id', '')), str(d.get('text', ''))
        if not re.fullmatch(r'[\w-]+', rid) or not text.strip() or len(text) > 5000:
            return self.reply(400, 'Chybí recept nebo text komentáře')
        add_comment(rid, str(d.get('name', '')), text)
        self.reply(200, 'Uloženo')


if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print('http://localhost:%d/' % port)
    http.server.ThreadingHTTPServer(('127.0.0.1', port), Handler).serve_forever()
