"""仅用 Python 3 标准库。查询当前 Markdown，或生成不联网的可携带快照。"""
import argparse, json, unicodedata, re
from pathlib import Path
root=Path(__file__).resolve().parent.parent
groups=['00导航','人物','设定','追踪','大纲','章纲','正文','发布','模板','归档']
def norm(s):
    return unicodedata.normalize('NFKC',s).casefold()
def docs():
    for group in groups:
        for path in sorted((root/group).rglob('*')):
            if path.suffix not in ['.md','.txt'] or path.is_symlink() or root not in path.resolve().parents: continue
            raw=path.read_text(encoding="utf-8")
            label={'00导航':'导航'}.get(group,group)
            rel=path.relative_to(root).as_posix()
            yield dict(cat=label, path=rel, title=('起点封面候选' if rel=='发布/README.md' else path.stem), body=raw, state=('接续导航' if rel=='00导航/创作接续.md' else '旧设候选' if rel.startswith('人物/旧设/') else '人物设定' if group=='人物' and path.stem in ('李昂','克劳斯','拉特','希尔','莉莉丝','程序员') else '人物总表' if rel=='人物/人物设定表.md' else '归档' if group=='归档' else '作者确认' if path.stem=='作者确认' or rel=='大纲/全书方向.md' else '讨论' if group in ('模板','大纲') or '待议' in rel or '候选名' in rel else '设定' if group=='设定' else '草稿' if group=='正文' and '草稿' in path.stem else '工作记录'))
def search(text,archive=False,cat=None):
    terms=norm(text).split()
    for d in docs():
        if cat and cat!=d['cat']:continue
        if not archive and d['cat']=='归档' and cat!='归档':continue
        if not all(t in norm(d['path']+' '+d['body']) for t in terms):continue
        matches=[(i,s.strip()) for i,s in enumerate(d['body'].splitlines(),1) if s.strip() and any(t in norm(s) for t in terms)]
        matches.sort(key=lambda m:-sum(t in norm(m[1]) for t in terms))
        yield d,matches
def build():
    data=json.dumps(list(docs()),ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    dest=root/'离线查阅.html'
    template=(root/'工具'/'书架.html.in').read_text(encoding='utf8')
    dest.write_text(template.replace('__BOOKDATA__',data),encoding='utf8')
    print('已更新',dest.name)
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('词',nargs='*')
    ap.add_argument('--含归档',action='store_true')
    ap.add_argument('--更新',action='store_true')
    ap.add_argument('--分类',choices=['导航']+groups[1:])
    ap.add_argument('--全部',action='store_true',help='展开全部匹配行')
    args=ap.parse_args()
    if args.更新:build()
    if args.词 or args.分类:
        hits=list(search(' '.join(args.词),args.含归档,args.分类))
        terms=norm(' '.join(args.词)).split()
        if terms:
            def priority(hit):
                d=hit[0]
                current=d['state']=='人物设定' and any(t in norm(d['body'].splitlines()[0]) for t in terms)
                # 同样命中时先查现行记录。指定标题仍然可直达原件、讨论或旧卡。
                status={'讨论':1, '旧设候选':2, '归档':3}.get(d['state'],0)
                return (not current, norm(d['title']) not in terms, status, d['title']=='术语索引')
            hits.sort(key=priority)
        for d,lines in hits:
            print('【'+d['state']+'】'+d['path'])
            for i,line in lines if args.全部 else lines[:3]:
                print(f'  L{i}  {line}')
        print(f'共 {len(hits)} 份')
    elif not args.更新:ap.print_help()
