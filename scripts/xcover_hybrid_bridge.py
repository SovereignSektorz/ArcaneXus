#!/data/data/com.termux/files/usr/bin/python
"""ArcaneXus XCover hybrid bridge; localhost-only; stdlib only."""
import json, os, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import Request, urlopen

LOCAL_URL=os.environ.get("LOCAL_LLAMA_URL","http://127.0.0.1:1131/v1/chat/completions")
DELL_URL=os.environ.get("DELL_ROUTER_URL","http://10.11.21.1:1124/chat")
MODEL=os.environ.get("LOCAL_MODEL","qwen-edge-0.5b")
PORT=int(os.environ.get("BRIDGE_PORT","1124"))
LOCAL_HEALTH_URL=os.environ.get("LOCAL_HEALTH_URL","http://127.0.0.1:1131/health")
LOCAL_PORT=int(os.environ.get("LOCAL_PORT","1131"))

def post(url,payload,timeout):
    req=Request(url,data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"},method="POST")
    with urlopen(req,timeout=timeout) as r: return json.loads(r.read().decode())

class H(BaseHTTPRequestHandler):
    def log_message(self,fmt,*args): print(time.strftime("%H:%M:%S"),fmt%args,flush=True)
    def reply(self,status,obj):
        body=json.dumps(obj).encode()
        self.send_response(status); self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(body))); self.send_header("Cache-Control","no-store")
        self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if self.path not in ("/","/health"): return self.reply(404,{"error":"not_found"})
        try:
            with urlopen(LOCAL_HEALTH_URL,timeout=1) as r: local=r.status==200
        except Exception: local=False
        return self.reply(200,{"service":"ArcaneXus XCover Edge Bridge","bridge":"online",
            "local_llama":"online" if local else "offline","local_model":MODEL,
            "local_port":LOCAL_PORT,"bridge_port":PORT,"dell_target":DELL_URL,
            "dell_status":"tested only when an escalation is requested"})
    def do_POST(self):
        if self.path!="/ask": return self.reply(404,{"error":"not_found"})
        try:
            n=int(self.headers.get("Content-Length","0"))
            if n<1 or n>65536: return self.reply(413,{"error":"invalid_body_size"})
            q=json.loads(self.rfile.read(n).decode()); prompt=str(q.get("prompt","")).strip()
            mode=str(q.get("mode","auto")).lower()
            if not prompt: return self.reply(400,{"error":"prompt_required"})
            if mode not in ("auto","edge","dell"): return self.reply(400,{"error":"invalid_mode"})
            heavy=len(prompt)>280 or any(x in prompt.lower() for x in
                ("debug this code","review this codebase","deep reasoning","architecture analysis","multi-file"))
            escalate=mode=="dell" or (mode=="auto" and heavy); dell_error=None
            if escalate:
                try:
                    d=post(DELL_URL,{"prompt":prompt,"route":"morningstar"},2.0)
                    if isinstance(d,dict) and d.get("response") is not None:
                        return self.reply(200,{"node":"dell-xps-8700","model":d.get("model"),
                            "response":d["response"],"fallback":False})
                    dell_error="unexpected_response"
                except Exception as e: dell_error=type(e).__name__
            try:
                d=post(LOCAL_URL,{"model":MODEL,"messages":[{"role":"user","content":prompt}],
                    "temperature":0.2,"max_tokens":384},120)
                return self.reply(200,{"node":"xcover-edge","model":MODEL,
                    "response":d["choices"][0]["message"]["content"],
                    "fallback":escalate,"dell_error":dell_error})
            except Exception as e:
                return self.reply(503,{"error":"local_model_unavailable","detail":type(e).__name__,
                    "dell_attempted":escalate,"dell_error":dell_error})
        except (ValueError,UnicodeDecodeError): return self.reply(400,{"error":"invalid_json"})
        except Exception as e: return self.reply(500,{"error":type(e).__name__})

if __name__=="__main__":
    print("ArcaneXus bridge listening on 127.0.0.1:%d"%PORT,flush=True)
    ThreadingHTTPServer(("127.0.0.1",PORT),H).serve_forever()
