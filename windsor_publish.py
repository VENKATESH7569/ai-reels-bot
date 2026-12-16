"""Windsor MCP client for one configured Instagram account. No write retries."""
import json
import os
import re
import requests


class Windsor:
    def __init__(self):
        self.account=os.environ["WINDSOR_INSTAGRAM_ACCOUNT"]
        self.username=os.environ["IG_EXPECTED_USERNAME"]
        if not self.account.isdecimal() or not self.username or not os.environ.get("WINDSOR_API_KEY"):
            raise RuntimeError("Missing Windsor Instagram account or key")
        self.client=requests.Session()
        self.client.headers.update({"Authorization":"Bearer "+os.environ["WINDSOR_API_KEY"],
            "Accept":"application/json, text/event-stream"})
        self.seq=0
        init=self.rpc("initialize",{"protocolVersion":"2025-06-18","capabilities":{},
                                   "clientInfo":{"name":"ai-reels-bot","version":"1.0"}})
        self.client.headers["MCP-Protocol-Version"]=init["protocolVersion"]
        self.rpc("notifications/initialized",{},notify=True)

    def rpc(self,method,params,notify=False,timeout=45):
        self.seq+=1
        req=dict(jsonrpc="2.0",method=method,params=params)
        if not notify:
            req["id"]=self.seq
        with self.client.post("https://mcp.windsor.ai/",json=req,stream=True,
                              allow_redirects=False,timeout=(12,timeout)) as r:
            if r.status_code not in (200,202,204):
                raise RuntimeError(f"Windsor {method}: HTTP {r.status_code}")
            if "mcp-session-id" in r.headers:
                self.client.headers["Mcp-Session-Id"]=r.headers["mcp-session-id"]
            if notify:
                return
            if "text/event-stream" in r.headers.get("Content-Type",""):
                replies=(json.loads(line[5:]) for line in r.iter_lines() if line.startswith(b"data:"))
            else:
                replies=iter([r.json()])
            for reply in replies:
                if reply.get("id")!=self.seq:
                    continue
                if "error" in reply:
                    raise RuntimeError(f"Windsor {method} error {reply['error'].get('code')}")
                return reply["result"]
        raise RuntimeError("No Windsor reply received")

    def tool(self,name,**args):
        result=self.rpc("tools/call",{"name":name,"arguments":args},timeout=420 if name=="execute_action" else 55)
        if result.get("isError"):
            raise RuntimeError(f"Windsor {name} failed. Verify delivery before taking further action.")
        text="".join(x["text"] for x in result.get("content",[]) if x["type"]=="text")
        try:
            return json.loads(text)
        except ValueError:
            return result.get("structuredContent") or text

    def verify(self):
        connected=self.tool("get_connectors")
        if isinstance(connected,dict):
            connected=connected.get("connectors",connected.get("result",[]))
        ok=any(str(a["id"])==self.account and a["name"].lower().lstrip("@")==self.username.lower().lstrip("@")
               for c in connected if c["id"]=="instagram" for a in c["accounts"])
        if not ok:
            raise RuntimeError("Windsor connection does not match intended Instagram profile")
        actions=self.tool("list_actions",connector="instagram")
        if isinstance(actions,dict):
            actions=actions.get("actions",actions.get("result",[]))
        action=next(a for a in actions if a["id"]=="create_video_post")
        keys=action["schema"]["properties"]
        if not {"video_url","caption","is_ai_generated","share_to_feed","thumb_offset"}<=keys.keys():
            raise RuntimeError("Unexpected Instagram publishing schema")
        print("Verified Windsor Instagram account and Reel action")

    def recent(self,day):
        data=self.tool("get_data",connector="instagram",accounts=[self.account],
                       fields=["date","media_id","media_permalink","media_caption"],
                       date_from=day,date_to=day,reasoning="Prevent duplicate scheduled Reels")
        if not isinstance(data,dict) or data.get("status")!="done" or "data" not in data:
            raise RuntimeError("Windsor media history unavailable")
        if data.get("total_rows",len(data["data"]))!=len(data["data"]):
            raise RuntimeError("Incomplete media history")
        return data["data"]


if __name__=="__main__":
    from datetime import datetime
    from publishing_slot import IST
    w=Windsor()
    w.verify()
    print("Publication history rows",len(w.recent(str(datetime.now(IST).date()))))
