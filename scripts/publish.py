import os, json, pathlib, urllib.request, urllib.parse, argparse, re
def api(method, **params):
    req=urllib.request.Request("https://api.telegra.ph/"+method, data=urllib.parse.urlencode(params).encode())
    with urllib.request.urlopen(req, timeout=30) as r:
        result=json.load(r)
    if not result.get("ok"):
        raise RuntimeError(result.get("error","Telegraph error"))
    return result["result"]
def node(tag,*children,**attrs):
    n={"tag":tag}
    if children: n["children"]=list(children)
    if attrs: n["attrs"]=attrs
    return n
def render(a):
    content=[node("p",node("a","Оригинальное видео",href=a["source"]))]
    if a.get("cover"): content.append(node("figure",node("img",src=a["cover"])))
    for s in a["sections"]:
        content.append(node("h3",s["heading"]))
        for paragraph in s.get("text","").split("\n\n"):
            if paragraph: content.append(node("p",paragraph))
        if s.get("items"): content.append(node("ul",*[node("li",item) for item in s["items"]]))
        for image in s.get("images",[]): content.append(node("figure",node("img",src=image["url"]),node("figcaption",image.get("caption",""))))
        for ref in s.get("references",[]):
            content.append(node("p",node("a",ref["label"],href=ref["url"])))
        for label,seconds in s.get("links",[]): content.append(node("p",node("a",label,href=a["source"]+"?t="+str(seconds))))
    return content
def telegram(method, **params):
    token=os.environ.get("TELEGRAM_TOKEN")
    if not token: raise SystemExit("Missing TELEGRAM_TOKEN")
    req=urllib.request.Request("https://api.telegram.org/bot"+token+"/"+method,
        data=json.dumps(params).encode(),headers={"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=30) as response:
            data=json.load(response)
    except Exception:
        raise SystemExit("Telegram API request failed: "+method) from None
    if not data.get("ok"): raise SystemExit("Telegram rejected "+method)
    return data["result"]

def notify(a,url):
    chat=os.environ.get("TELEGRAM_CHAT_ID")
    if not chat: raise SystemExit("Missing TELEGRAM_CHAT_ID")
    bot=telegram("getMe")
    member=telegram("getChatMember",chat_id=chat,user_id=bot["id"])
    if member.get("status")!="administrator" or not member.get("can_post_messages"):
        raise SystemExit("Bot lacks posting rights")
    message="Snowboard Lab\n\n"+a["title"]+"\n\n"+url
    telegram("sendMessage",chat_id=chat,text=message)
    print("Telegram publication confirmed")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("article",type=pathlib.Path)
    p.add_argument("--publish",action="store_true")
    p.add_argument("--path")
    p.add_argument("--notify",action="store_true")
    args=p.parse_args()
    a=json.loads(args.article.read_text())
    nodes=render(a)
    def visible(n):
        if isinstance(n,str): return n
        return "\n".join(visible(child) for child in n.get("children",[]))
    plain=a["title"]+"\n"+"\n".join(visible(n) for n in nodes)
    words=len(re.findall(r"[^\W\d_]+(?:[-’\u0027][^\W\d_]+)*",plain,re.UNICODE))
    letters=sum(ch.isalpha() for ch in plain)
    print(f"Article metrics: {words} words; {letters} letters; {len(plain)} characters")
    content=json.dumps(nodes,ensure_ascii=False)
    if len(content.encode())>64000: raise ValueError("Content too large")
    if not args.publish:
        print("Validated:",a["title"],len(content.encode()),"bytes")
        return
    params=dict(access_token=os.environ["TELEGRAPH_TOKEN"],title=a["title"],author_name="Snowboard Lab",content=content,return_content="false")
    page_path=args.path or a.get("page_path")
    if page_path: params["path"]=page_path
    result=api("editPage" if page_path else "createPage",**params)
    print(result["url"])
    if args.notify: notify(a,result["url"])
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"],"a") as f: f.write("[Published article]("+result["url"]+")\n")
if __name__=="__main__": main()
