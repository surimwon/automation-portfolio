"""Minimal local stdio MCP tools server, pinned to protocol 2025-11-25.
Only synthetic, in-memory data. No SQL input, arbitrary file access or mutation tool.
This is an independent portfolio reproduction, not a production company MCP server.
"""
import json
import sys
from ops import connect, seed, report

TOOL={'name':'get_operations_health','description':'Read synthetic queue reconciliation, unassigned requests and elapsed-hour delays. No customer content.',
      'inputSchema':{'type':'object','properties':{},'additionalProperties':False},
      'annotations':{'readOnlyHint':True,'destructiveHint':False,'idempotentHint':True,'openWorldHint':False}}

def run():
    db=connect(); seed(db); initialized=False; ready=False
    for line in sys.stdin:
        request=None
        try:
            request=json.loads(line)
            if not isinstance(request,dict) or request.get('jsonrpc')!='2.0' or not isinstance(request.get('method'),str):
                raise ValueError('Invalid JSON-RPC request')
            method=request['method']; params=request.get('params',{})
            if not isinstance(params,dict): raise ValueError('Params must be an object')
            if method=='notifications/initialized' and initialized:
                ready=True; continue
            if 'id' not in request: continue
            if method=='initialize':
                initialized=True
                result={'protocolVersion':'2025-11-25','capabilities':{'tools':{}},'serverInfo':{'name':'synthetic-ops-portfolio','version':'1.0.0'}}
            elif method=='ping': result={}
            elif not ready:
                raise ValueError('Initialize the session first')
            elif method=='tools/list': result={'tools':[TOOL]}
            elif method=='tools/call':
                if params.get('name')!=TOOL['name']:
                    raise ValueError('Unknown tool')
                if params.get('arguments',{})!={}:
                    raise ValueError('This tool accepts no arguments')
                result={'content':[{'type':'text','text':json.dumps(report(db),ensure_ascii=False)}],'isError':False}
            else:
                print(json.dumps({'jsonrpc':'2.0','id':request['id'],'error':{'code':-32601,'message':'Method not found'}}),flush=True); continue
            response={'jsonrpc':'2.0','id':request['id'],'result':result}
        except json.JSONDecodeError:
            response={'jsonrpc':'2.0','id':None,'error':{'code':-32700,'message':'Parse error'}}
        except ValueError as exc:
            if isinstance(request,dict) and 'id' not in request: continue
            response={'jsonrpc':'2.0','id':request.get('id') if isinstance(request,dict) else None,'error':{'code':-32602,'message':str(exc)}}
        print(json.dumps(response,ensure_ascii=False),flush=True)

if __name__=='__main__': run()
