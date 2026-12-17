import os, json, pathlib, urllib.request, urllib.parse, argparse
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
        for label,seconds in s.get("links",[]): content.append(node("p",node("a",label,href=a["source"]+"?t="+str(seconds))))
    return content
def main():
    p=argparse.ArgumentParser()
    p.add_argument("article",type=pathlib.Path)
    p.add_argument("--publish",action="store_true")
    p.add_argument("--path")
    args=p.parse_args()
    a=json.loads(args.article.read_text())
    content=json.dumps(render(a),ensure_ascii=False)
    if len(content.encode())>64000: raise ValueError("Content too large")
    if not args.publish:
        print("Validated:",a["title"],len(content.encode()),"bytes")
        return
    params=dict(access_token=os.environ["TELEGRAPH_TOKEN"],title=a["title"],author_name="Snowboard Lab",content=content,return_content="false")
    page_path=args.path or a.get("page_path")
    if page_path: params["path"]=page_path
    result=api("editPage" if page_path else "createPage",**params)
    print(result["url"])
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"],"a") as f: f.write("[Published article]("+result["url"]+")\n")
if __name__=="__main__": main()
