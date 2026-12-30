from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QKeySequence
from PySide6.QtWidgets import *
from pathlib import Path
from .labels import atomic, classes

def button(title, callback):
    b = QPushButton(title)
    b.setAutoDefault(False)
    b.clicked.connect(lambda:callback())
    return b

class Settings(QDialog):
    def __init__(self,h,title,headers):
        super().__init__(h)
        self.h = h
        self.setWindowTitle(title)
        self.resize(570,510)
        self.layout_ = QVBoxLayout(self)
        self.table = QTableWidget(0,len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().hide()
        self.layout_.addWidget(self.table)
        self.footer = QHBoxLayout()
        self.layout_.addLayout(self.footer)
        self.footer.addStretch()
        self.footer.addWidget(button('取消',self.reject))
        self.footer.addWidget(button('确定',self.accept))

class Keys(Settings):
    def __init__(self,h):
        super().__init__(h,'快捷键设置',['功能','主快捷键','备用快捷键'])
        search = QLineEdit(placeholderText='搜索功能')
        self.layout_.insertWidget(0,search)
        self.rows = {}
        for i,(k,a) in enumerate(h.actions.items()):
            self.table.insertRow(i)
            self.table.setCellWidget(i,0,QLabel(a.text()))
            edits = []
            for j in [1,2]:
                editor = QKeySequenceEdit()
                editor.setMaximumSequenceLength(1)
                editor.setClearButtonEnabled(True)
                editor.setFinishingKeyCombinations([])
                self.table.setCellWidget(i,j,editor)
                edits.append(editor)
            self.rows[k] = edits
            self.setkeys(k,a.shortcuts())
        search.textChanged.connect(lambda t:[self.table.setRowHidden(i,t.lower() not in a.text().lower()) for i,a in enumerate(h.actions.values())])
        self.footer.insertWidget(0,button('全部恢复',lambda:[self.reset(k) for k in self.rows]))
        self.footer.insertWidget(1,button('恢复当前项',self.current))
        self.footer.insertWidget(2,button('应用',self.apply))

    def current(self):
        i = self.table.currentRow()
        if i>=0:
            self.reset(list(self.rows)[i])

    def reset(self,k):
        self.setkeys(k,[QKeySequence(s) for s in self.h.defaults[k]])

    def setkeys(self,k,keys):
        for j,edit in enumerate(self.rows[k]):
            edit.setKeySequence(keys[j] if j<len(keys) else QKeySequence())

    def apply(self):
        seen,values = {},{}
        for k,edits in self.rows.items():
            values[k] = []
            for e in edits:
                s = e.keySequence().toString()
                if s:
                    if s in seen:
                        self.h.warn(f'{s} 冲突：{seen[s]} / {self.h.actions[k].text()}')
                        return False
                    seen[s] = self.h.actions[k].text()
                    values[k].append(s)
        self.h.cfg.setdefault('keys',{}).update(values)
        self.h.bind()
        self.h.store()
        return True

    def accept(self):
        if self.apply():
            super().accept()

class Categories(Settings):
    def __init__(self,h):
        super().__init__(h,'类别设置',['ID','类别名称','显示颜色'])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        for i,s in enumerate(h.names):
            self.add(s,h.color(i))
        for i,(title,fn) in enumerate([('加载',self.load),('导出',self.export),('添加',self.add),('删除末项',self.remove)]):
            self.footer.insertWidget(i,button(title,fn))
        self.layout_.insertWidget(0,QLabel('双击名称编辑，点击色块修改颜色。修改后可导出为 classes.txt。'))

    def add(self,name='',color=None):
        i = self.table.rowCount()
        self.table.insertRow(i)
        self.table.setCellWidget(i,0,QLabel(str(i)))
        self.table.setItem(i,1,QTableWidgetItem(name or f'class_{i}'))
        b = button('',lambda:self.pick(b))
        self.table.setCellWidget(i,2,b)
        self.paint(b,color or self.h.color(i))
        self.table.setCurrentCell(i,1)

    def paint(self,b,c):
        b.setText(c.name())
        b.setStyleSheet(f'background:{c.name()};color:{"black" if c.lightness()>145 else "white"}')

    def pick(self,b):
        c = QColorDialog.getColor(QColor(b.text()),self)
        if c.isValid():
            self.paint(b,c)

    def remove(self):
        n = self.table.rowCount()
        if n and self.table.currentRow()==n-1:
            self.table.removeRow(n-1)
        else:
            self.h.warn('只允许删除最后一个类别，避免其他 ID 改变。')

    def load(self):
        f = QFileDialog.getOpenFileName(self,'加载类别','','类别 (*.txt *.yaml *.yml)')[0]
        if f:
            try:
                names = classes(Path(f))
                self.table.setRowCount(0)
                for s in names:
                    self.add(s)
            except Exception as e:
                self.h.warn(str(e))

    def names(self):
        return [self.table.item(i,1).text().strip() for i in range(self.table.rowCount())]

    def export(self):
        if not self.names() or not all(self.names()):
            return self.h.warn('请填写类别名称')
        f = QFileDialog.getSaveFileName(self,'导出类别','classes.txt','文本 (*.txt)')[0]
        if f:
            try:
                atomic(f,('\n'.join(self.names())+'\n').encode())
            except OSError as e:
                self.h.warn(str(e))

    def accept(self):
        if not all(self.names()):
            return self.h.warn('请填写类别名称')
        self.h.cfg['colors'] = [self.table.cellWidget(i,2).text() for i in range(self.table.rowCount())]
        self.h.setnames(self.names())
        super().accept()
