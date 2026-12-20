"""Chetavni PDF API with bounded LocalStack persistence and local HTTP routes."""
from __future__ import annotations
import base64, json, os, uuid
from socket import timeout as SocketTimeout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib3.exceptions import ConnectTimeoutError as Urllib3ConnectTimeout, MaxRetryError, NewConnectionError, ReadTimeoutError

from pypdf import PdfReader
from botocore.exceptions import ConnectTimeoutError, EndpointConnectionError
try:
    from .parser import parse_bulletin
except ImportError:
    from parser import parse_bulletin

LOCALSTACK_ENDPOINT=os.getenv("LOCALSTACK_ENDPOINT")
AWS_REGION=os.getenv("AWS_DEFAULT_REGION","us-east-1")
AWS_KEY=os.getenv("AWS_ACCESS_KEY_ID","test")
AWS_SECRET=os.getenv("AWS_SECRET_ACCESS_KEY","test")
S3_BUCKET=os.getenv("S3_BUCKET","chetavni-bulletins")
TABLE_NAME=os.getenv("TABLE_NAME",os.getenv("DYNAMODB_TABLE","ChetavniBulletins"))

def extract_pdf(data: bytes)->str:
    import io
    return "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(data)).pages)

def _store(data: bytes, parsed: dict)->dict:
    try:
        import boto3
        from botocore.config import Config
        endpoint=(LOCALSTACK_ENDPOINT or "").strip() or (None if os.getenv("AWS_LAMBDA_FUNCTION_NAME") else "http://localhost:4566")
        cfg=Config(connect_timeout=1,read_timeout=2,retries={"max_attempts":0}) if endpoint else Config()
        common=dict(region_name=AWS_REGION,config=cfg); (common.update(endpoint_url=endpoint,aws_access_key_id=AWS_KEY,aws_secret_access_key=AWS_SECRET) if endpoint else None)
        s3=boto3.client("s3",**common); ddb=boto3.client("dynamodb",**common)
        if endpoint:
            if S3_BUCKET not in [b["Name"] for b in s3.list_buckets().get("Buckets",[])]: s3.create_bucket(Bucket=S3_BUCKET)
            try: ddb.describe_table(TableName=TABLE_NAME)
            except ddb.exceptions.ResourceNotFoundException:
                ddb.create_table(TableName=TABLE_NAME,KeySchema=[{"AttributeName":"bulletin_id","KeyType":"HASH"},{"AttributeName":"item_type","KeyType":"RANGE"}],AttributeDefinitions=[{"AttributeName":"bulletin_id","AttributeType":"S"},{"AttributeName":"item_type","AttributeType":"S"}],BillingMode="PAY_PER_REQUEST")
        key=f"{parsed['bulletin_id']}/bulletin.pdf"
        s3.put_object(Bucket=S3_BUCKET,Key=key,Body=data,ContentType="application/pdf")
        items=[]
        for kind,payload in (("bulletin",parsed),("cards",parsed["cards"])):
            ddb.put_item(TableName=TABLE_NAME,Item={"bulletin_id":{"S":parsed["bulletin_id"]},"item_type":{"S":kind},"payload":{"S":json.dumps(payload,ensure_ascii=False)}})
            items.append({"bulletin_id":parsed["bulletin_id"],"item_type":kind})
        return {"status":"stored","s3_bucket":S3_BUCKET,"s3_key":key,"dynamodb_table":TABLE_NAME,"dynamodb_record_id":parsed["bulletin_id"],"dynamodb_items":items}
    except (ConnectTimeoutError, EndpointConnectionError, Urllib3ConnectTimeout, MaxRetryError, NewConnectionError, ReadTimeoutError, URLError, SocketTimeout, TimeoutError, OSError) as exc:
        return {"status":"offline_fallback","error":f"AWS-compatible storage unavailable at {LOCALSTACK_ENDPOINT or 'AWS endpoint'}: {exc}"}
    except Exception as exc:
        return {"status":"offline_fallback","error":f"LocalStack storage failed at {LOCALSTACK_ENDPOINT}: {exc}"}

def process(data: bytes, bulletin_id: str|None=None)->dict:
    text=extract_pdf(data)
    result=parse_bulletin(text)
    result["bulletin_id"]=bulletin_id or str(uuid.uuid4())
    result["cards"]=[{**a,"language":"en","text":a["text"],"text_hi":a["text_hi"]} for a in result["actions"]]
    result["storage"]=_store(data,result)
    return result

def _json(status:int,payload:dict)->dict:
    return {"statusCode":status,"headers":{"content-type":"application/json; charset=utf-8"},"body":json.dumps(payload,ensure_ascii=False)}

def handler(event,context):
    """Lambda Function URL compatibility."""
    path=urlsplit(event.get("rawPath",event.get("path","/api/upload"))).path
    method=event.get("requestContext",{}).get("http",{}).get("method",event.get("httpMethod","POST"))
    if method=="OPTIONS": return _json(204,{})
    if method=="GET" and path=="/healthz": return _json(200,{"status":"ok"})
    if method=="GET" and path=="/api/replay":
        return _replay_response()
    if method=="POST" and path=="/api/upload":
        try:
            body=event.get("body") or ""
            data=base64.b64decode(body) if event.get("isBase64Encoded") else body.encode()
            return _json(200,process(data))
        except Exception as exc: return _json(400,{"error":str(exc)})
    return _json(404,{"error":"Not found"})

def _replay_response():
    try:
        candidates=[Path(__file__).resolve().parent/"sample"/"imd_20_12_2026.pdf",Path(__file__).resolve().parents[1]/"sample"/"imd_20_12_2026.pdf"]
        pdf=next((p for p in candidates if p.exists()),candidates[-1])
        return _json(200,process(pdf.read_bytes(),"replay-2026-12-20"))
    except Exception as exc: return _json(500,{"error":f"Replay bulletin unavailable: {exc}"})

class Request(BaseHTTPRequestHandler):
    def _cors(self):
        origin=self.headers.get("Origin","")
        allowed=origin if origin in ("http://localhost:8080","http://127.0.0.1:8080","http://localhost:8000","http://127.0.0.1:8000") else "*"
        self.send_header("Access-Control-Allow-Origin",allowed)
        self.send_header("Vary","Origin")
        self.send_header("Access-Control-Allow-Methods","GET,POST,OPTIONS")
        self.send_header("Access-Control-Allow-Headers","content-type")
        self.send_header("Access-Control-Max-Age","600")
    def _send(self,result):
        body=result.get("body","").encode("utf-8")
        self.send_response(result["statusCode"]); self.send_header("Content-Type","application/json; charset=utf-8"); self.send_header("Content-Length",str(len(body))); self._cors(); self.end_headers()
        if body: self.wfile.write(body)
    def do_OPTIONS(self):
        self.send_response(204); self._cors(); self.end_headers()
    def do_GET(self):
        path=urlsplit(self.path).path
        if path=="/healthz": return self._send(_json(200,{"status":"ok"}))
        if path=="/api/replay": return self._send(_replay_response())
        return self._send(_json(404,{"error":"Not found","path":path}))
    def do_POST(self):
        path=urlsplit(self.path).path
        if path!="/api/upload": return self._send(_json(404,{"error":"Not found","path":path}))
        try:
            length=int(self.headers.get("Content-Length","0"))
            result=process(self.rfile.read(length))
            return self._send(_json(200,result))
        except Exception as exc: return self._send(_json(400,{"error":str(exc)}))
    def log_message(self,fmt,*args): print(f"{self.address_string()} - {fmt % args}")

if __name__=="__main__":
    print("Chetavni API listening on 0.0.0.0:8000",flush=True)
    ThreadingHTTPServer(("0.0.0.0",8000),Request).serve_forever()
