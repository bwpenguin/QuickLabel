"""QuickLabel vector identity and controls, drawn on a 24-unit grid."""
from PySide6.QtCore import Qt, QSize, QBuffer, QIODevice
from PySide6.QtGui import QIcon, QPixmap, QColor, QPainter
from PySide6.QtWidgets import QApplication,QToolButton,QGridLayout,QWidget,QSizePolicy
from PySide6.QtSvg import QSvgRenderer

from importlib.resources import files
LOGO = files('quicklabel.assets').joinpath('QuickLabel.svg').read_bytes()

PATHS = {
'prev':'M20 12H4M11 5L4 12L11 19',
'next':'M4 12H20M13 5L20 12L13 19',
'save':'M4 3H16L21 8V21H3V3Z M8 3V9H15V3 M7 21V14H17V21',
'undo':'M10 4L4 10L10 16 M4 10H14Q21 10 21 18V20',
'redo':'M14 4L20 10L14 16 M20 10H10Q3 10 3 18V20',
'select':'M4 3L20 13L13 14L9 21Z M13 14L19 21',
'draw':'M3 3H7V7H3Z M17 17H21V21H17Z M7 5H19V17 M5 7V19H17',
'brush':'M8 13L17 3Q21 1 21 5L12 16Z M8 13C3 13 6 19 2 20Q12 22 12 16',
'delete':'M3 6H21 M9 6V3H15V6 M5 6L6 21H18L19 6 M10 10V17 M14 10V17',
'in':'M17 10A7 7 0 1 1 3 10A7 7 0 1 1 17 10 M15 15L21 21 M7 10H13 M10 7V13',
'out':'M17 10A7 7 0 1 1 3 10A7 7 0 1 1 17 10 M15 15L21 21 M7 10H13',
'fit':'M3 9V4H8 M16 4H21V9 M3 15V20H8 M16 20H21V15 M8 9H16V15H8Z',
'keys':'M2 5H22V19H2Z M6 9H6.3 M10 9H10.3 M14 9H14.3 M18 9H18.3 M6 12H6.3 M10 12H10.3 M14 12H14.3 M18 12H18.3 M8 15.5H16',
'categories':'M3 3H12L22 13L13 22L3 12Z M9 8A1 1 0 1 1 7 8A1 1 0 1 1 9 8',
'back':'M15 5L8 12L15 19',
'forward':'M9 5L16 12L9 19'
}

def render(svg,size):
    pix = QPixmap(size,size)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    QSvgRenderer(svg).render(painter)
    painter.end()
    return pix

def brand():
    icon = QIcon()
    for n in (16,24,32,48,64,128,256):
        icon.addPixmap(render(LOGO,n))
    return icon

def symbol(path,fg,disabled):
    icon = QIcon()
    for mode,state,color in [(QIcon.Normal,QIcon.Off,fg),(QIcon.Normal,QIcon.On,'#ffffff'),
                             (QIcon.Disabled,QIcon.Off,disabled)]:
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="{path}" stroke="{color}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" fill="none"/></svg>'
        for n in (18,36,54):
            icon.addPixmap(render(svg.encode(),n),mode,state)
    return icon

GROUPS = ['prev next','save undo redo','select draw brush delete','out in fit','keys categories']

def toolbar(w):
    w.bar = QWidget()
    w.bar.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed)
    w.bar.setObjectName('operations')
    w.grid = QGridLayout(w.bar)
    w.grid.setContentsMargins(5,3,5,3)
    w.grid.setSpacing(2)
    w.tools = []
    for group in GROUPS:
        for k in group.split():
            b = QToolButton()
            b.setDefaultAction(w.actions[k])
            b.setIconSize(QSize(15,15))
            b.setFocusPolicy(Qt.TabFocus)
            b.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
            w.tools.append(b)
    for i,b in enumerate(w.tools):
        w.grid.addWidget(b,0,i)
    w.grid.setAlignment(Qt.AlignLeft|Qt.AlignVCenter)

def fit_tools(w):
    if not hasattr(w,'tools'):
        return
    for b in w.tools:
        b.ensurePolished()
        b.setFixedSize(max(54,b.fontMetrics().horizontalAdvance(b.text())+29),27)
    w.setMinimumWidth(sum(b.width() for b in w.tools)+2*(len(w.tools)-1)+10)

def style(w,dark):
    bg,fg,panel,line,muted,tint = (('#19262f','#e5eff3','#21333f','#394f5a','#8299a6','#2c4957') if dark else
        ('#edf2f5','#19354a','#ffffff','#d3dfe5','#899ba5','#def1f1'))
    active = '#087474'
    for k,path in PATHS.items():
        w.actions[k].setIcon(symbol(path,fg,muted))
    w.setStyleSheet(f"""
    QWidget {{font: 10pt "Microsoft YaHei UI"; color:{fg};}}
    QMainWindow,QDialog,QMenuBar,QToolBar {{background:{bg};}}
    QMenuBar::item {{padding:5px 10px;}}
    QToolBar {{background:{panel};spacing:3px;padding:6px;border:0;border-bottom:1px solid {line};}}
    QToolBar::separator {{background:{line};width:1px;margin:6px 3px;}}
    QToolButton,QPushButton {{background:{panel};border:1px solid {line};border-radius:5px;padding:4px 7px;min-height:22px;}}
    QWidget#operations {{background:{panel};border-bottom:1px solid {line};}}
    QWidget#operations QToolButton {{padding:0 1px;font-size:12px;border-radius:4px;}}
    QToolButton:hover,QPushButton:hover,QMenuBar::item:selected,QMenu::item:selected {{background:{tint};}}
    QToolButton:checked {{background:{active};color:white;}}
    QToolButton:disabled,QPushButton:disabled {{color:{muted};}}
    QMenu,QListWidget,QTableWidget,QLineEdit,QComboBox,QKeySequenceEdit,QHeaderView::section {{background:{panel};border:1px solid {line};padding:4px;border-radius:5px;}}
    QLineEdit,QComboBox {{min-height:23px;padding-left:8px;}}
    QMenu::item {{padding:6px 26px;}}
    QTableWidget {{gridline-color:{line};}}
    QListWidget::item {{padding:6px 5px;border-left:3px solid transparent;}}
    QListWidget::item:hover {{background:{bg};}}
    QListWidget::item:selected {{background:{tint};border-left-color:#14a49c;color:{fg};}}
    QCheckBox {{spacing:8px;min-height:23px;}}
    QCheckBox::indicator {{width:15px;height:15px;}}
    QToolButton:focus,QPushButton:focus,QLineEdit:focus,QComboBox:focus,QListWidget:focus {{border:1px solid #14968f;}}
    QLabel[heading="true"] {{font-size:11pt;font-weight:600;padding:5px 0 3px;}}
    QScrollBar:horizontal {{height:9px;background:{panel};}}
    QScrollBar:vertical {{width:9px;background:{panel};}}
    QScrollBar::handle {{background:{muted};border-radius:4px;min-width:20px;min-height:20px;}}
    QScrollBar::add-line,QScrollBar::sub-line {{width:0;height:0;}}
    QSplitter::handle {{background:{line};}}
    QStatusBar {{background:#12344b;color:white;padding:3px 8px;}}
    QStatusBar QLabel {{color:#edf6fa;min-height:23px;}}
    QStatusBar::item {{border:0;}}
    QToolTip {{color:#172439;background:#f3f6ff;}}
    """)
    fit_tools(w)

if __name__=='__main__':
    import struct
    from pathlib import Path
    app = QApplication([])
    sizes = [16,20,24,32,40,48,64,128,256]
    directory = struct.pack('<HHH',0,1,len(sizes))
    payload = b''
    for n in sizes:
        buf = QBuffer()
        buf.open(QIODevice.WriteOnly)
        render(LOGO,n).save(buf,'PNG')
        data = bytes(buf.data())
        directory += struct.pack('<BBBBHHII',n%256,n%256,0,0,1,32,len(data),6+16*len(sizes)+len(payload))
        payload += data
    Path('assets/QuickLabel.ico').write_bytes(directory+payload)



from PySide6.QtWidgets import QStyledItemDelegate, QStyle
from PySide6.QtCore import QRect

class SideRow(QStyledItemDelegate):
    """Category actions and image instances have distinct visual grammars."""
    def __init__(self,host,view,category):
        super().__init__(view)
        self.host = host
        self.category = category

    def sizeHint(self,option,index):
        return QSize(90,42 if self.category else 31)

    def paint(self,p,opt,index):
        data = index.data(Qt.UserRole)
        if not data:
            return
        cid,detail = data
        dark = self.host.cfg.get('dark',False)
        selected = opt.state & QStyle.State_Selected
        hover = opt.state & QStyle.State_MouseOver
        color = self.host.color(cid)
        fg,muted,line,accent = (('#f0f7fa','#b2c9d3','#46616e','#56dac9') if dark else
                                ('#143447','#526879','#d4e0e7','#087474'))
        r = opt.rect.adjusted(1,2,-1,-2)
        p.save()
        p.setClipRect(r)
        p.setRenderHint(QPainter.Antialiasing)
        font = opt.font
        font.setPixelSize(13)
        font.setBold(self.category)
        p.setFont(font)
        if self.category:
            bg = QColor(color)
            bg.setAlpha(48 if selected else 26 if hover else 13)
            p.setBrush(bg)
            p.setPen(color if selected or hover else QColor(line))
            p.drawRoundedRect(r.adjusted(1,1,-1,-1),5,5)
            p.fillRect(r.left()+5,r.top()+6,5,r.height()-12,color)
            left = 18
            width = min(max(25,p.fontMetrics().horizontalAdvance(detail)+12),r.width()//2) if detail else 0
            if width:
                cap = QRect(r.right()-width-7,r.top()+7,width,24)
                p.setBrush(QColor('#21333f' if dark else '#ffffff'))
                p.setPen(QColor(line))
                p.drawRoundedRect(cap,4,4)
                p.setPen(QColor(fg))
                p.drawText(cap,Qt.AlignCenter,p.fontMetrics().elidedText(detail,Qt.ElideRight,width-4))
            right = width+14
        else:
            if selected or hover:
                p.fillRect(r,QColor(('#2c4957' if dark else '#def1f1') if selected else ('#293f4d' if dark else '#edf2f5')))
            if selected:
                p.fillRect(r.left(),r.top(),3,r.height(),QColor(accent))
            font.setPixelSize(12)
            p.setFont(font)
            p.setPen(QColor(accent if selected else muted))
            p.drawText(r.adjusted(7,0,0,0),Qt.AlignVCenter|Qt.AlignLeft,f'#{index.row()+1:02}')
            p.setBrush(Qt.NoBrush)
            p.setPen(QColor(color))
            p.drawRect(r.left()+41,r.center().y()-5,11,10)
            left,right = 60,5
            if r.width()>=185:
                p.setPen(QColor(muted))
                p.drawText(r.adjusted(0,0,-6,0),Qt.AlignVCenter|Qt.AlignRight,detail)
                right = p.fontMetrics().horizontalAdvance(detail)+15
        p.setPen(QColor(fg))
        text = r.adjusted(left,0,-right,0)
        p.drawText(text,Qt.AlignVCenter|Qt.AlignLeft,p.fontMetrics().elidedText(index.data(),Qt.ElideRight,max(0,text.width())))
        p.restore()
