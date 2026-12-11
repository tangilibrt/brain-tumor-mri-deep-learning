import functools, sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
h = functools.partial(SimpleHTTPRequestHandler, directory=r"C:/Users/tangu/PycharmProjects/tangilibrt.github.io")
h.log_message = lambda *a, **k: None
ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), h).serve_forever()
