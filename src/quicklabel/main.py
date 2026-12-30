import sys, json, os, traceback
from collections import OrderedDict
from copy import deepcopy
from pathlib import Path
from PySide6.QtCore import *
from PySide6.QtGui import *
from PySide6.QtWidgets import *
from .canvas import Canvas
from . import visuals, DISPLAY_VERSION
from importlib.resources import files
from .labels import atomic, Document, classes
from .dialogs import Keys, Categories, button

ROOT = Path(sys.executable if getattr(sys,'frozen',False) else __file__).resolve().parent
CONFIG = (ROOT if getattr(sys,'frozen',False) else Path(QStandardPaths.writableLocation(QStandardPaths.AppConfigLocation))/'QuickLabel')/'config.json'
COLORS = ['#2075db','#ed8126','#0f9778','#9462cf','#dd4466','#387d88','#c38e12']
SUFFIXES = {'.png','.jpg','.jpeg','.webp','.bmp','.tiff','.tif'}

class Signals(QObject):
    done = Signal(object,object)

class Job(QRunnable):
    def __init__(self,fn):
        super().__init__()
        self.fn = fn
        self.signals = Signals()

    def run(self):
        try:
            result = self.fn()
        except Exception as exc:
            self.signals.done.emit(None,exc)
        else:
            self.signals.done.emit(result,None)

def image(path):
    reader = QImageReader(str(path))
    im = reader.read()
    if im.isNull():
        raise ValueError(f'{path}: {reader.errorString()}')
    return im

def read_doc(src,out,rel):
    for root in dict.fromkeys([out,src]):
        if root:
            p = root/rel.with_suffix('.txt')
            try:
                return Document(p.read_bytes(),str(p)),True
            except FileNotFoundError:
                continue
    return Document(),False

def scan(folder,recursive):
    files = sorted((p.relative_to(folder) for p in (folder.rglob('*') if recursive else folder.iterdir())
                    if p.suffix.lower() in SUFFIXES and p.is_file()),key=lambda p:str(p).casefold())
    seen = set()
    for p in files:
        key = p.with_suffix('.txt')
        if key in seen:
            raise ValueError(f'同名图片的标签路径冲突：{key}')
        seen.add(key)
    return files

class Window(QMainWindow):
    def __init__(self,config=CONFIG):
        super().__init__()
        self.config = config
        try:
            self.cfg = json.loads(config.read_text(encoding='utf8'))
        except (OSError,ValueError):
            self.cfg = {}
        self.src = self.out = self.folder = self.rel = None
        self.ready = self.dirty = False
        self.doc = Document()
        self.boxes,self.files,self.names = [],[],[]
        self.sel = set()
        self.cid = -1
        self.seq = self.filterseq = self.scanno = 0
        self.cache = OrderedDict()
        self.history = OrderedDict()
        self.jobs = set()
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(4)
        self.actions,self.defaults = {},{}
        self.locked = self.hovering = False
        self.showboxes = self.shownames = True
        self.canvas = Canvas(self)
        self.resize(1320,840)
        self.setWindowTitle('QuickLabel')
        self.setWindowIcon(visuals.brand())
        self.menus()
        self.layout_ui()
        self.canvas.setFocus()
        self.setnames(self.cfg.get('names',[]))
        self.theme(self.cfg.get('dark',False))
        if self.cfg.get('geometry'):
            self.restoreGeometry(QByteArray.fromHex(self.cfg['geometry'].encode()))
            self.split.setSizes(self.cfg.get('sizes',[215,860,235]))
        self.status()

    def job(self,fn,callback,priority=0):
        job = Job(fn)
        self.jobs.add(job)
        def deliver(result,err):
            self.jobs.discard(job)
            callback(result,err)
        job.signals.done.connect(deliver,Qt.QueuedConnection)
        self.pool.start(job,priority)

    def warn(self,msg):
        QMessageBox.warning(self,'QuickLabel',str(msg))

    def store(self):
        self.cfg.update(geometry=bytes(self.saveGeometry().toHex()).decode(),sizes=self.split.sizes(),
                        names=self.names,brush=[b.currentIndex() for b in self.brush])
        try:
            atomic(self.config,json.dumps(self.cfg,ensure_ascii=False,indent=2).encode())
        except OSError as e:
            self.warn(f'设置无法持久化：{e}')

    def closeEvent(self,e):
        self.canvas.cancel()
        if not self.resolve():
            return e.ignore()
        self.seq+=1
        self.filterseq+=1
        self.scanno+=1
        self.pool.clear()
        self.store()
        e.accept()

    def act(self,k,title,keys,fn,menu=None):
        a = QAction(title,self)
        a.setAutoRepeat(False)
        self.actions[k] = a
        self.defaults[k] = keys.split('|') if keys else []
        a.triggered.connect(lambda checked=False:self.invoke(fn))
        self.addAction(a)
        if menu:
            menu.addAction(a)
        return a

    def invoke(self,fn):
        if self.canvas.drag:
            self.canvas.cancel()
        fn()

    def menus(self):
        f,e,v,b,s,h = [self.menuBar().addMenu(t) for t in ['文件(&F)','编辑(&E)','视图(&V)','标注(&B)','设置(&S)','帮助(&H)']]
        self.editmenu = e
        a = self.act
        a('images','打开图片目录','Ctrl+O',lambda:self.directory('folder'),f)
        a('labels','打开标签目录','Ctrl+L',lambda:self.directory('src'),f)
        a('classes','加载类别文件','Ctrl+K',self.loadclasses,f)
        a('output','设置保存目录','Ctrl+Shift+O',lambda:self.directory('out'),f)
        f.addSeparator()
        a('save','保存','S|Ctrl+S',lambda:self.save(True),f)
        a('as','另存为','Ctrl+Shift+S',self.saveas,f)
        f.addAction('退出',self.close)
        a('undo','撤销','Ctrl+Z',lambda:self.undo(False),e)
        a('redo','重做','Ctrl+Y',lambda:self.undo(True),e)
        a('delete','删除','Delete',self.delete,e)
        a('all','全选检测框','Ctrl+A',lambda:self.select(set(range(len(self.boxes)))),e)
        a('cancel','取消选择','Esc',lambda:(self.tool('select'),self.select(set())),e)
        for k,t,key,n in [('in','放大','+',1.2),('out','缩小','-',1/1.2),('fit','适应','Ctrl+0',0),('actual','原始尺寸','Ctrl+1',1)]:
            a(k,t,key,lambda n=n:self.canvas.zoom(n),v)
        a('pan','平移画布','',lambda:self.tool('pan'),v)
        for k,t,key in [('showboxes','显示检测框','H'),('shownames','显示类别名称','T'),('left','显示图片列表',''),('right','显示标注侧栏','')]:
            ac = a(k,t,key,lambda k=k:self.showpart(k),v)
            ac.setCheckable(True)
            ac.setChecked(True)
        a('prev','上一张','A|Left',lambda:self.movefile(-1),b)
        a('next','下一张','D|Right',lambda:self.movefile(1),b)
        for k,t,key in [('select','选择','V'),('draw','画框','W'),('brush','类别刷','B')]:
            a(k,t,key,lambda k=k:self.tool(k),b)
        self.modes = QActionGroup(self)
        for k in ('select','draw','brush','pan'):
            self.actions[k].setCheckable(True)
            self.modes.addAction(self.actions[k])
        self.actions['select'].setChecked(True)
        a('back','上一框','Shift+Tab',lambda:self.step(-1),b)
        a('forward','下一框','Tab',lambda:self.step(1),b)
        a('lock','锁定检测框','L',lambda:self.checks['lock'].toggle(),b)
        order = b.addMenu('检测框切换顺序')
        self.ordergroup = QActionGroup(self)
        for i,title in enumerate(['从左到右','从上到下','按行阅读','原始顺序']):
            ac = order.addAction(title)
            ac.setCheckable(True)
            self.ordergroup.addAction(ac)
            ac.setChecked(i==self.cfg.get('order',0))
            ac.triggered.connect(lambda checked,i=i:self.cfg.update(order=i))
        self.general = s.addMenu('常规设置')
        for k,t,d in [('recursive','递归读取子目录',True),('hover','悬停快捷键修改类别',False)]:
            ac = self.general.addAction(t)
            ac.setCheckable(True)
            ac.setChecked(self.cfg.get(k,d))
            ac.toggled.connect(lambda flag,k=k:self.option(k,flag))
        self.hovering = self.cfg.get('hover',False)
        a('keys','快捷键设置','',lambda:Keys(self).exec(),s)
        a('categories','类别设置','',lambda:Categories(self).exec(),s)
        dark = s.addMenu('外观设置').addAction('深色主题')
        dark.setCheckable(True)
        dark.setChecked(self.cfg.get('dark',False))
        dark.toggled.connect(self.theme)
        h.addAction('使用说明',lambda:QMessageBox.information(self,'使用说明',files('quicklabel.help').joinpath('user-guide.md').read_text(encoding='utf8')[:950]))
        h.addAction('关于',lambda:QMessageBox.about(self,'QuickLabel',f'QuickLabel {DISPLAY_VERSION} · YOLO 矩形框标注\nPython / PySide6'))
        visuals.toolbar(self)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        visuals.fit_tools(self)

    def theme(self,dark):
        self.cfg['dark'] = dark
        visuals.style(self,dark)

    def layout_ui(self):
        self.split = QSplitter()
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(0)
        layout.addWidget(self.bar)
        layout.addWidget(self.split,1)
        self.setCentralWidget(container)
        self.left,self.right = QWidget(),QWidget()
        for w in [self.left,self.canvas,self.right]:
            self.split.addWidget(w)
        self.split.setStretchFactor(1,1)
        self.split.setSizes([215,860,235])
        l,r = QVBoxLayout(self.left),QVBoxLayout(self.right)
        l.addWidget(QLabel('图片列表'))
        self.search = QLineEdit(placeholderText='搜索文件名')
        self.search.setClearButtonEnabled(True)
        self.counts,self.filterclass = QComboBox(),QComboBox()
        self.counts.addItems(['全部图片','无标签文件','0 个目标','1 个目标','2 个目标','3 个及以上'])
        self.list = QListWidget()
        self.list.setUniformItemSizes(True)
        for w in [self.search,self.counts,self.filterclass,self.list]:
            l.addWidget(w)
        self.search.textChanged.connect(self.filter)
        self.counts.currentIndexChanged.connect(self.filter)
        self.filterclass.currentIndexChanged.connect(self.filter)
        self.list.currentRowChanged.connect(self.openrow)
        r.addWidget(QLabel('类别列表'))
        self.types = QListWidget()
        self.types.setItemDelegate(visuals.SideRow(self,self.types,True))
        self.types.setMouseTracking(True)
        self.types.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.types.itemClicked.connect(lambda item:self.clicktype(self.types.row(item)))
        r.addWidget(self.types,2)
        self.brushpanel = QWidget()
        form = QFormLayout(self.brushpanel)
        self.brush = [QComboBox(),QComboBox()]
        for title,combo in zip(['左键','右键'],self.brush):
            form.addRow(title,combo)
        self.brushpanel.hide()
        r.addWidget(self.brushpanel)
        r.addWidget(QLabel('当前图片标注'))
        self.targets = QListWidget()
        self.targets.setItemDelegate(visuals.SideRow(self,self.targets,False))
        self.targets.setMouseTracking(True)
        self.targets.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.targets.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.targets.itemSelectionChanged.connect(self.fromlist)
        r.addWidget(self.targets,2)
        nav = QHBoxLayout()
        for k in ('back','forward'):
            btn = QToolButton()
            btn.setDefaultAction(self.actions[k])
            btn.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
            btn.setIconSize(QSize(18,18))
            btn.setFixedHeight(36)
            btn.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Fixed)
            nav.addWidget(btn)
        r.addLayout(nav)
        self.checks = {}
        for k,t in [('lock','锁定检测框'),('auto','自动保存'),('advance','修改类别后自动选择下一框'),('flip','保存后自动进入下一张')]:
            box = self.checks[k] = QCheckBox(t)
            box.toggled.connect(lambda flag,k=k:self.option(k,flag))
            box.setChecked(self.cfg.get(k,k=='auto'))
            r.addWidget(box)
        for title in (self.left.findChildren(QLabel)+self.right.findChildren(QLabel)):
            if title.text() in ('图片列表','类别列表','当前图片标注'):
                title.setProperty('heading',True)
        self.info = QLabel()
        self.info.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
        self.statusBar().addWidget(self.info,1)
        self.indicator = QLabel()
        self.statusBar().addPermanentWidget(self.indicator)
        self.save_state = QLabel()
        self.statusBar().addPermanentWidget(self.save_state)
        self.checks['auto'].toggled.connect(self.status)

    def option(self,k,flag):
        self.cfg[k] = flag
        if k=='lock':
            self.canvas.cancel()
            self.locked = flag
            if flag and self.canvas.mode=='draw':
                self.tool('select')
            for key in ('delete','draw'):
                self.actions[key].setEnabled(not flag)
            self.canvas.viewport().update()
        elif k=='hover':
            self.hovering = flag
        elif k=='recursive' and self.folder:
            self.directory('folder',self.folder)
        elif k=='auto' and flag and self.dirty:
            self.save()

    def showpart(self,k):
        flag = self.actions[k].isChecked()
        if k in ('left','right'):
            getattr(self,k).setVisible(flag)
        else:
            setattr(self,k,flag)
            self.canvas.viewport().update()

    def tool(self,k):
        self.canvas.cancel()
        self.canvas.mode = k
        if k=='draw':
            self.canvas.pointer = self.canvas.viewport().mapFromGlobal(QCursor.pos())
        self.canvas.viewport().update()
        self.actions[k].setChecked(True)
        self.brushpanel.setVisible(k=='brush')
        self.canvas.setCursor({'pan':Qt.OpenHandCursor,'draw':Qt.CrossCursor,'brush':Qt.PointingHandCursor}.get(k,Qt.ArrowCursor))

    def name(self,i):
        return self.names[i] if 0<=i<len(self.names) else f'class_{i}'

    def color(self,i):
        colors = self.cfg.get('colors',[])
        return QColor(colors[i] if i<len(colors) else COLORS[i%len(COLORS)])

    def icon(self,i):
        p = QPixmap(14,14)
        p.fill(self.color(i))
        return QIcon(p)

    def loadclasses(self):
        f = QFileDialog.getOpenFileName(self,'加载类别文件',self.cfg.get('classfile',''),'类别 (*.txt *.yaml *.yml)')[0]
        if f:
            try:
                self.setnames(classes(Path(f)))
                self.cfg['classfile'] = f
            except Exception as e:
                self.warn(e)

    def setnames(self,names):
        self.names = names
        self.cid = 0 if names else -1
        for k in list(self.actions):
            if k.startswith('class_'):
                a = self.actions.pop(k)
                self.removeAction(a)
                a.deleteLater()
        for i,name in enumerate(names):
            self.act(f'class_{i}',f'类别 {i} · {name}',str((i+1)%10) if i<10 else '',lambda i=i:self.shorttype(i))
        for j,b in enumerate(self.brush):
            ix = b.currentIndex() if b.count() else self.cfg.get('brush',[0,1])[j]
            b.clear()
            b.addItems(names)
            b.setCurrentIndex(ix if 0<=ix<len(names) else j if j<len(names) else -1)
        with QSignalBlocker(self.filterclass):
            self.filterclass.clear()
            self.filterclass.addItems(['全部类别']+names)
        self.bind()
        self.refresh()
        if self.files:
            self.filter()

    def bind(self):
        for k,a in self.actions.items():
            a.setShortcuts([QKeySequence(s) for s in self.cfg.get('keys',{}).get(k,self.defaults[k])])
            a.setToolTip(a.text()+'  '+a.shortcut().toString())
        self.types.clear()
        for i,name in enumerate(self.names):
            key = self.actions[f'class_{i}'].shortcut().toString()
            item = QListWidgetItem(name)
            item.setData(Qt.UserRole,(i,f'ID {i}'))
            item.setToolTip(f'{name}  ·  ID {i}' + (f'  ·  快捷键 {key}' if key else ''))
            self.types.addItem(item)
        self.types.setCurrentRow(self.cid)
        self.checks['lock'].setToolTip(self.actions['lock'].toolTip())

    def directory(self,k,path=None):
        if not self.resolve():
            return
        path = path or QFileDialog.getExistingDirectory(self,{'folder':'打开图片目录','src':'打开标签目录','out':'设置保存目录'}[k],self.cfg.get(k,''))
        if not path:
            return
        path = Path(path)
        self.cfg[k] = str(path)
        self.seq+=1
        self.filterseq+=1
        self.history.clear()
        self.pending = None
        self.ready = False
        if k=='folder':
            self.folder = path
            self.cache.clear()
            self.rel = None
            self.files = []
            self.list.clear()
            self.canvas.scene().clear()
            self.boxes,self.sel = [],set()
            self.refresh()
            self.scanno+=1
            token = self.scanno
            self.info.setText('正在扫描目录…')
            recursive = self.cfg.get('recursive',True)
            def done(items,err):
                if token!=self.scanno:
                    return
                if err:
                    self.info.setText('目录读取失败')
                    return self.warn(err)
                self.files = items
                self.list.addItems([str(p) for p in items])
                for j,p in enumerate(items):
                    self.list.item(j).setToolTip(str(p))
                self.filter()
                if items:
                    self.list.setCurrentRow(0)
                else:
                    self.info.setText('未找到图片')
            self.job(lambda:scan(path,recursive),done,2)
        else:
            setattr(self,k,path)
            if self.files:
                self.openrow(max(0,self.list.currentRow()))
                self.filter()
            self.status()

    def filter(self,*args):
        self.filterseq+=1
        token = self.filterseq
        count,cid = self.counts.currentIndex(),self.filterclass.currentIndex()-1
        q = self.search.text().lower()
        src,out,files = self.src,self.out,self.files
        def apply(result,err):
            if token!=self.filterseq or err:
                return
            with QSignalBlocker(self.list):
                for i,visible in enumerate(result):
                    self.list.item(i).setHidden(not visible)
        def matches():
            result = []
            for p in files:
                if token!=self.filterseq:
                    return []
                visible = q in str(p).lower()
                if visible and (count or cid>=0):
                    try:
                        doc,exists = read_doc(src,out,p)
                        n = len(doc.boxes)
                        visible = [True,not exists,n==0,n==1,n==2,n>=3][count] and (cid<0 or any(b.cid==cid for b in doc.boxes))
                    except (ValueError,OSError):
                        visible = False
                result.append(visible)
            return result
        if count or cid>=0:
            self.job(matches,apply)
        else:
            apply(matches(),None)

    def movefile(self,step):
        row = self.list.currentRow()+step
        while 0<=row<len(self.files):
            if not self.list.item(row).isHidden():
                self.list.setCurrentRow(row)
                return
            row+=step

    def remember(self,path,im):
        self.cache[path] = im
        self.cache.move_to_end(path)
        while len(self.cache)>5 or (len(self.cache)>1 and sum(v.sizeInBytes() for v in self.cache.values())>256*1024**2):
            self.cache.popitem(last=False)

    def openrow(self,row):
        self.canvas.cancel()
        if not 0<=row<len(self.files):
            return
        if not self.resolve():
            with QSignalBlocker(self.list):
                self.list.setCurrentRow(self.files.index(self.rel))
            return
        self.seq+=1
        token = self.seq
        self.canvas.cancel()
        self.canvas.scene().clear()
        self.ready = False
        self.rel = rel = self.files[row]
        self.boxes,self.sel = [],set()
        self.refresh()
        self.info.setText('正在读取  '+str(rel))
        src,out,folder = self.src,self.out,self.folder
        cached = self.cache.get(rel)
        def read():
            if self.seq!=token:
                return None
            im = cached if cached is not None else image(folder/rel)
            return im,read_doc(src,out,rel)[0]
        def done(result,err):
            if self.seq!=token:
                return
            if err:
                self.info.setText('加载失败 · '+str(rel))
                return self.warn(err)
            im,self.doc = result
            self.remember(rel,im)
            self.boxes = deepcopy(self.doc.boxes)
            self.ready = True
            self.canvas.picture(im)
            if not self.search.hasFocus():
                self.canvas.setFocus()
            self.refresh()
            for j in [row-1,row+1]:
                if 0<=j<len(self.files):
                    p = self.files[j]
                    if p not in self.cache:
                        self.job(lambda p=p:image(folder/p) if self.seq==token else None,
                                 lambda im,e,p=p:self.remember(p,im) if self.seq==token and im is not None else None,-1)
            if getattr(self,'pending',None):
                dest,redo = self.pending
                self.pending = None
                if dest==self.rel:
                    self.undo(redo)
        self.job(read,done,4)

    def status(self,*args):
        if not hasattr(self,'info'):
            return
        self.save_state.setText('  ●  自动保存  ' if self.checks['auto'].isChecked() else '  ○  手动保存  ')
        self.save_state.setStyleSheet('color:#6df1da;font-weight:600;' if self.checks['auto'].isChecked() else 'color:#ffda92;')
        dest = self.out or self.src
        if self.ready:
            self.setWindowTitle(f'QuickLabel  ·  {self.rel}'+(' *' if self.dirty else ''))
            self.info.setText(f'  {self.list.currentRow()+1} / {len(self.files)}     {self.canvas.W} × {self.canvas.H}     目标 {len(self.boxes)} 个     {self.canvas.transform().m11():.0%}     '+('未保存' if self.dirty else '就绪'))
        else:
            self.info.setText('  文件  →  打开图片目录')
        self.indicator.setText('保存至  '+(self.fontMetrics().elidedText(str(dest),Qt.ElideMiddle,320) if dest else '未设置'))
        self.indicator.setToolTip(f'图片：{self.folder}\n标签：{self.src}\n保存：{dest}')

    def resolve(self):
        if not self.dirty:
            return True
        if self.checks['auto'].isChecked():
            return self.save()
        m = QMessageBox
        answer = m.question(self,'未保存的修改',f'是否保存 {self.rel} 的修改？',m.Save|m.Discard|m.Cancel)
        if answer==m.Discard:
            self.dirty = False
            self.history.pop(self.rel,None)
            return True
        return answer==m.Save and self.save()

    def save(self,manual=False):
        if not self.ready:
            return False
        if not (self.out or self.src):
            path = QFileDialog.getExistingDirectory(self,'选择标签保存目录',str(self.folder))
            if not path:
                self.checks['auto'].setChecked(False)
                return False
            chosen = Path(path)
            target = chosen/self.rel.with_suffix('.txt')
            if target.exists() and QMessageBox.question(self,'标签已存在',f'覆盖 {target}？',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)!=QMessageBox.Yes:
                self.checks['auto'].setChecked(False)
                return False
            self.out = chosen
        dest = (self.out or self.src)/self.rel.with_suffix('.txt')
        try:
            data = self.doc.encode(self.boxes)
            atomic(dest,data)
        except OSError as exc:
            self.checks['auto'].setChecked(False)
            self.warn(f'保存失败，已暂停自动保存，请检查目录后重试。\n{exc}')
            return False
        self.dirty = False
        self.status()
        self.statusBar().showMessage('已保存  '+dest.name,1600)
        if manual and self.checks['flip'].isChecked():
            self.movefile(1)
        return True

    def saveas(self):
        if self.ready:
            path = QFileDialog.getSaveFileName(self,'另存为',self.rel.with_suffix('.txt').name,'YOLO (*.txt)')[0]
            if path:
                try:
                    atomic(path,self.doc.encode(self.boxes))
                except OSError as e:
                    self.warn(e)

    def fromlist(self):
        self.sel = {self.targets.row(item) for item in self.targets.selectedItems()}
        self.canvas.viewport().update()

    def select(self,ids):
        self.sel = ids
        with QSignalBlocker(self.targets):
            self.targets.clearSelection()
            for i in ids:
                if i<self.targets.count():
                    item = self.targets.item(i)
                    item.setSelected(True)
                    self.targets.scrollToItem(item)
        self.canvas.viewport().update()

    def refresh(self):
        with QSignalBlocker(self.targets):
            self.targets.clear()
            for i,b in enumerate(self.boxes):
                item = QListWidgetItem(self.name(b.cid))
                size = f'{round(b.xywh[2]*self.canvas.W)} × {round(b.xywh[3]*self.canvas.H)}'
                item.setData(Qt.UserRole,(b.cid,size))
                item.setToolTip(f'框 {i+1}   {self.name(b.cid)}   {size} px')
                self.targets.addItem(item)
        self.select(self.sel & set(range(len(self.boxes))))
        self.status()

    def step(self,direction,auto=False):
        if not self.boxes:
            return
        order = self.cfg.get('order',0)
        ids = list(range(len(self.boxes)))
        if order!=3:
            def key(i):
                x,y,w,h = self.boxes[i].xywh
                return [(x,y),(y,x),(int(y*10),x)][order]
            ids.sort(key=key)
        if not auto and self.canvas.hover is not None:
            hits = self.canvas.hits(self.canvas.mapToScene(self.canvas.viewport().mapFromGlobal(QCursor.pos())))
            if len(hits)>1:
                ids = [i for i in ids if i in hits]
        cur = next(iter(self.sel),None)
        pos = ids.index(cur) if cur in ids else (-1 if direction>0 else 0)
        target = ids[(pos+direction)%len(ids)]
        if auto and pos==len(ids)-1:
            return
        self.select({target})
        if not auto and self.canvas.hover is not None:
            self.canvas.hover = target if target in hits else None

    def clicktype(self,cid):
        self.cid = cid
        if self.canvas.mode=='brush':
            self.brush[0].setCurrentIndex(cid)
        elif self.canvas.mode!='draw':
            self.assign(cid)
        self.canvas.setFocus()

    def shorttype(self,cid):
        self.cid = cid
        self.types.setCurrentRow(cid)
        if self.canvas.mode=='draw':
            return
        if self.hovering and self.canvas.hover is not None and self.canvas.hover<len(self.boxes):
            self.select({self.canvas.hover})
        self.assign(cid)

    def assign(self,cid):
        if not self.ready or not self.sel or cid<0:
            return
        before = deepcopy(self.boxes)
        for i in self.sel:
            self.boxes[i].cid = cid
        if self.commit(before) and len(self.sel)==1 and self.checks['advance'].isChecked():
            self.step(1,True)

    def delete(self):
        if self.locked or not self.sel:
            return
        before = deepcopy(self.boxes)
        self.boxes = [b for i,b in enumerate(self.boxes) if i not in self.sel]
        self.canvas.hover = None
        self.sel.clear()
        self.commit(before)

    def commit(self,before):
        if self.boxes==before:
            return True
        stack,redo = self.history.setdefault(self.rel,([],[]))
        stack.append((self.doc,before))
        del stack[:-100]
        redo.clear()
        self.history.move_to_end(self.rel)
        if len(self.history)>2:
            self.history.popitem(last=False)
        return self.changed()

    def changed(self):
        self.dirty = True
        self.refresh()
        return not self.checks['auto'].isChecked() or self.save()

    def undo(self,redo):
        if not self.ready:
            return
        stacks = self.history.get(self.rel,([],[]))
        stack = stacks[int(redo)]
        if not stack:
            if not redo and self.history:
                dest = next(reversed(self.history))
                if dest!=self.rel and self.history[dest][0]:
                    self.pending = dest,redo
                    self.list.setCurrentRow(self.files.index(dest))
            return
        doc,boxes = stack[-1]
        if self.locked and [b.xywh for b in boxes]!=[b.xywh for b in self.boxes]:
            return self.warn('此操作会改变检测框，请先解除锁定')
        stacks[int(not redo)].append((self.doc,self.boxes))
        self.doc,self.boxes = stack.pop()
        self.sel.clear()
        self.canvas.hover = None
        self.changed()

def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    win = Window(Path(os.environ.get('QUICKLABEL_SMOKE_CONFIG',str(CONFIG))) if '--smoke' in sys.argv else CONFIG)
    win.show()
    if '--smoke' in sys.argv:
        QTimer.singleShot(300,app.quit)
    return app.exec()

if __name__=='__main__':
    sys.exit(main())
