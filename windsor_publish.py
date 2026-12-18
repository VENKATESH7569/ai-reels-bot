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

    def verify_profile(self):
        connected=self.tool("get_connectors")
        if isinstance(connected,dict):
            connected=connected.get("connectors",connected.get("result",[]))
        ok=any(str(a["id"])==self.account and a["name"].lower().lstrip("@")==self.username.lower().lstrip("@")
               for c in connected if c["id"]=="instagram" for a in c["accounts"])
        if not ok:
            raise RuntimeError("Windsor connection does not match intended Instagram profile")

    def verify(self):
        self.verify_profile()
        actions=self.tool("list_actions",connector="instagram")
        if isinstance(actions,dict):
            actions=actions.get("actions",actions.get("result",[]))
        action=next(a for a in actions if a["id"]=="create_video_post")
        keys=action["schema"]["properties"]
        if not {"video_url","caption","is_ai_generated","share_to_feed","thumb_offset"}<=keys.keys():
            raise RuntimeError("Unexpected Instagram publishing schema")
        print("Verified Windsor Instagram account and Reel action")

    def publish(self,params):
        # Exactly one network attempt. Never repeat on timeout or ambiguous reply.
        result=self.tool("execute_action",connector="instagram",account=self.account,
                         action="create_video_post",params=params)
        return media_id(result,self.account)

    def recent(self,day):
        data=self.tool("get_data",connector="instagram",accounts=[self.account],
                       fields=["date","media_id","media_permalink","media_caption"],
                       date_from=day,date_to=day,reasoning="Prevent duplicate scheduled Reels")
        if not isinstance(data,dict) or data.get("status")!="done" or "data" not in data:
            raise RuntimeError("Windsor media history unavailable")
        if data.get("total_rows",len(data["data"]))!=len(data["data"]):
            raise RuntimeError("Incomplete media history")
        return data["data"]


def media_id(reply,account):
    if isinstance(reply,dict):
        if reply.get("error") or reply.get("success") is False:
            raise RuntimeError("Windsor reported an error, reconcile before retrying")
        if "result" in reply:
            return media_id(reply["result"],account)
        value=str(reply.get("media_id",""))
        if value.isdigit() and value!=account:
            return value
    if isinstance(reply,str):
        match=re.search(r"Published video post.*?account (\d+)\. Media id: (\d+)",reply,re.I|re.S)
        if match and match[1]==account and match[2]!=account:
            return match[2]
    raise RuntimeError("Missing publication receipt, reconcile with Instagram before retrying")


def check_recent(items,history,tag,caption):
    day=tag.split("/")[-1][:10]
    other={str(r["instagram_media_id"]) for r in history if r.get("instagram_media_id")
           and r.get("slot_tag")!=tag}
    for item in items:
        if str(item.get("media_id")) in other:
            continue
        if item.get("date")==day and ("/reel/" in str(item.get("media_permalink",""))
                                      or item.get("media_caption")==caption):
            raise RuntimeError("Unmatched Reel already on Instagram for this day. Check manually.")


def preflight(tag,history,caption):
    import time
    for delay in (0,5,15):
        time.sleep(delay)
        try:
            client=Windsor()
            client.verify()
            items=client.recent(tag.split("/")[-1][:10])
            break
        except (requests.RequestException,RuntimeError,ValueError):
            if delay==15:
                raise
    check_recent(items,history,tag,caption)
    return client


def deliver(path,script,tag,history,epoch):
    import time
    import uploaders
    from morning import wait_until
    if not tag or any(r.get("slot_tag")==tag and ("instagram" in r.get("platforms",[]) or r.get("instagram_media_id"))
                      for r in history):
        raise RuntimeError("Missing slot or existing Instagram receipt")
    url=uploaders.host_video(path)
    for delay in (0,4,8,15):
        time.sleep(delay)
        try:
            with requests.get(url,headers={"Range":"bytes=0-127"},stream=True,timeout=20) as probe:
                if probe.ok and b"ftyp" in next(probe.iter_content(128),b""):
                    break
        except requests.RequestException:
            continue
    else:
        raise RuntimeError("Public video URL unavailable")
    wait_until(epoch-90)
    text=uploaders.caption(script,"instagram")
    client=preflight(tag,history,text)
    params=dict(video_url=url,caption=text,thumb_offset=int(script.get("cover_frame_ms",600)),
                share_to_feed=True,is_ai_generated=True)
    wait_until(epoch-8)
    from publishing_slot import guard_request
    guard_request(tag)
    uploaders.reserve_instagram(tag)
    wait_until(epoch)
    guard_request(tag)
    return client.publish(params)


if __name__=="__main__":
    from datetime import datetime
    from publishing_slot import IST
    if tag:=os.getenv("CHECK_SLOT"):
        import release_morning as release
        import uploaders
        release.target(tag)
        rows,row=release.record(tag)
        if not row or not row.get("instagram_queued") or release.released(tag):
            raise RuntimeError("Slot missing, not queued or already reserved")
        script=release.download_reviewed(row,tag)
        preflight(tag,rows,uploaders.caption(script,"instagram"))
        print("Verified scheduled artifact, account, action and Instagram history. No write attempted.")
        raise SystemExit(0)
    w=Windsor()
    w.verify()
    print("Publication history rows",len(w.recent(str(datetime.now(IST).date()))))
