"""Lossless YOLO text storage. Empty lines belong to the document, not to the UI."""
from dataclasses import dataclass
from pathlib import Path
import math, os, re, tempfile
import yaml

def atomic(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        except Exception:
            f.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)

@dataclass
class Box:
    cid: int
    xywh: tuple
    line: int = -1
    changed: bool = False

    def render(self, original):
        if original and not self.changed:
            if int(original.split()[0]) == self.cid:
                return original
            return re.sub(r'^(\s*)\d+', lambda m:m[1]+str(self.cid), original, count=1)
        return str(self.cid)+' '+ ' '.join(f'{v:.12f}' for v in self.xywh)

class Document:
    def __init__(self, data=b'', name=''):
        self.bom = data.startswith(b'\xef\xbb\xbf')
        self.lines = data.decode('utf-8-sig').splitlines(keepends=True)
        self.boxes = []
        for i, line in enumerate(self.lines):
            if not line.strip():
                continue
            try:
                c, x, y, w, h = line.split()
                values = tuple(map(float,(x,y,w,h)))
                if not c.isdecimal() or not all(math.isfinite(v) and 0<=v<=1 for v in values) or min(values[2:])<=0:
                    raise ValueError
                self.boxes.append(Box(int(c),values,i))
            except ValueError:
                raise ValueError(f'{name} 第 {i+1} 行不是有效 YOLO 检测框\n{line[:100]}') from None

    def encode(self, boxes):
        if not boxes:
            return b''
        existing = {b.line:b for b in boxes if b.line>=0}
        result = []
        for i,line in enumerate(self.lines):
            if not line.strip():
                result.append(line)
            elif i in existing:
                b = existing[i]
                result.append(b.render(line)+(line[len(line.rstrip('\r\n')):] if b.changed else ''))
        text = ''.join(result)
        for b in boxes:
            if b.line<0:
                if text and not text.endswith(('\r','\n')):
                    text+='\n'
                text+=b.render(None)+'\n'
        return text.encode('utf-8-sig' if self.bom else 'utf-8')

def classes(path):
    text = path.read_text(encoding='utf-8-sig')
    names = yaml.safe_load(text)['names'] if path.suffix.lower() in ('.yaml','.yml') else text.splitlines()
    if isinstance(names,dict):
        pairs = sorted((int(k),v) for k,v in names.items())
        if [i for i,_ in pairs]!=list(range(len(pairs))):
            raise ValueError('类别 ID 必须从 0 连续编号')
        names = [v for _,v in pairs]
    if not isinstance(names,list) or not names or any(n is None or not str(n).strip() for n in names):
        raise ValueError('类别名称不能为空')
    return [str(n).strip() for n in names]
