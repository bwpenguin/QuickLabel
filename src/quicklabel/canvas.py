from copy import deepcopy
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QColor, QPen, QPixmap
from PySide6.QtWidgets import QGraphicsView, QGraphicsScene
from .labels import Box

class Canvas(QGraphicsView):
    def __init__(self, host):
        super().__init__()
        self.h = host
        self.setScene(QGraphicsScene(self))
        self.setBackgroundBrush(QColor('#252a33'))
        self.setMouseTracking(True)
        self.setTransformationAnchor(self.ViewportAnchor.AnchorUnderMouse)
        self.setFocusPolicy(Qt.ClickFocus)
        self.W = self.H = 1
        self.drag = None
        self.hover = None
        self.fit = True
        self.mode = 'select'
        self.pointer = None

    def picture(self, image):
        self.scene().clear()
        self.W,self.H = image.width(), image.height()
        self.scene().addPixmap(QPixmap.fromImage(image)).setTransformationMode(Qt.SmoothTransformation)
        self.setSceneRect(0,0,self.W,self.H)
        self.hover = self.drag = None
        self.zoom(0)

    def zoom(self, factor):
        self.fit = factor==0
        if self.fit:
            self.fitInView(self.sceneRect(),Qt.KeepAspectRatio)
        elif factor==1:
            self.resetTransform()
        elif .005 < self.transform().m11()*factor < 100:
            self.scale(factor,factor)
        self.h.status()

    def resizeEvent(self,e):
        super().resizeEvent(e)
        if self.fit and self.scene().items():
            self.zoom(0)

    def wheelEvent(self,e):
        if not self.drag:
            self.zoom(1.2 if e.angleDelta().y()>0 else 1/1.2)

    def rect(self,b):
        x,y,w,h = b.xywh
        return QRectF((x-w/2)*self.W,(y-h/2)*self.H,w*self.W,h*self.H)

    def hits(self,p):
        d = 5/self.transform().m11()
        return sorted([i for i,b in enumerate(self.h.boxes) if self.rect(b).adjusted(-d,-d,d,d).contains(p)],
                      key=lambda i:self.h.boxes[i].xywh[2]*self.h.boxes[i].xywh[3])

    def drawForeground(self,p,area):
        h = self.h
        if not h.showboxes or not h.ready:
            return
        p.save()
        p.resetTransform()
        for i in sorted(range(len(h.boxes)),key=lambda j:(j in h.sel,j==self.hover)):
            b = h.boxes[i]
            r = self.mapFromScene(self.rect(b)).boundingRect()
            color = h.color(b.cid)
            active = i in h.sel
            hover = self.hover==i and (h.hovering or self.mode=='brush')
            p.setPen(QPen(QColor('#101923'),6 if active else 3))
            p.drawRect(r)
            p.setPen(QPen(color,4 if active else 2))
            p.drawRect(r)
            if hover:
                p.setPen(QPen(Qt.white,2,Qt.DashLine))
                p.drawRect(r.adjusted(-3,-3,3,3))
            if active and not h.locked:
                for pt in [r.topLeft(),r.topRight(),r.bottomLeft(),r.bottomRight()]:
                    p.fillRect(pt.x()-4,pt.y()-4,8,8,color)
            if h.shownames:
                title = ' '+h.name(b.cid)+' '
                size = p.fontMetrics().horizontalAdvance(title)+6
                y = r.top()-23 if r.top()>=23 else r.top()+2
                p.fillRect(r.left(),y,size,23,color)
                p.setPen(Qt.black if color.lightness()>145 else Qt.white)
                p.drawText(r.left()+2,y+17,title)
        if self.drag in ('draw','area'):
            p.setPen(QPen(Qt.white,2,Qt.DashLine))
            p.drawRect(self.mapFromScene(QRectF(self.start,self.end).normalized()).boundingRect())
        if self.mode=='draw' and self.pointer is not None and self.drag!='pan':
            bounds = self.mapFromScene(self.sceneRect()).boundingRect().intersected(self.viewport().rect())
            pos = self.mapFromScene(self.end) if self.drag=='draw' else self.pointer
            if bounds.contains(pos):
                p.setClipRect(bounds)
                x,y = pos.x(),pos.y()
                for color,width in [('#aa071621',3),('#ffffff',1)]:
                    pen = QPen(QColor(color),width)
                    pen.setCapStyle(Qt.FlatCap)
                    pen.setDashPattern([6/width,4/width])
                    p.setPen(pen)
                    p.drawLine(bounds.left(),y,bounds.right(),y)
                    p.drawLine(x,bounds.top(),x,bounds.bottom())
                p.setPen(QPen(QColor('#102737'),3))
                p.drawLine(x-5,y,x+5,y)
                p.drawLine(x,y-5,x,y+5)
                p.setPen(QPen(QColor('#59ffec'),1))
                p.drawLine(x-5,y,x+5,y)
                p.drawLine(x,y-5,x,y+5)
        p.restore()

    def point(self,e):
        p = self.mapToScene(e.position().toPoint())
        return QPointF(min(self.W,max(0.,p.x())),min(self.H,max(0.,p.y())))

    def mousePressEvent(self,e):
        self.pointer = e.position().toPoint()
        h = self.h
        self.setFocus()
        if self.drag or not h.ready:
            return
        if e.button()==Qt.MiddleButton or self.mode=='pan':
            self.drag = 'pan'
            self.prev = e.position()
            return
        if not h.showboxes:
            return
        raw = self.mapToScene(e.position().toPoint())
        if not self.sceneRect().contains(raw):
            return
        self.start = self.end = self.point(e)
        ids = self.hits(raw)
        i = self.hover if self.hover in ids else (ids[0] if ids else None)
        if self.mode=='brush':
            if i is not None:
                cid = h.brush[0 if e.button()==Qt.LeftButton else 1].currentIndex()
                if cid>=0:
                    h.select({i})
                    h.assign(cid)
            return
        if e.button()==Qt.RightButton:
            if i is not None and i not in h.sel:
                h.select({i})
            h.editmenu.exec(e.globalPosition().toPoint())
            return
        if self.mode=='draw' and not h.locked:
            if h.cid>=0:
                self.drag = 'draw'
            else:
                h.warn('请先加载或添加类别')
        elif i is None:
            h.select(set())
            self.drag = 'area'
        elif e.modifiers() & Qt.ControlModifier:
            h.select(h.sel^{i})
        else:
            h.select({i})
            if not h.locked:
                self.before = deepcopy(h.boxes)
                self.index = i
                r = self.rect(h.boxes[i])
                d = 6/self.transform().m11()
                self.edge = [abs(a-b)<d for a,b in zip((raw.x(),raw.x(),raw.y(),raw.y()),(r.left(),r.right(),r.top(),r.bottom()))]
                self.drag = 'edit'
        self.viewport().update()

    def mouseMoveEvent(self,e):
        self.pointer = e.position().toPoint()
        if self.drag=='pan':
            diff = self.prev-e.position()
            self.prev = e.position()
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value()+round(diff.x()))
            self.verticalScrollBar().setValue(self.verticalScrollBar().value()+round(diff.y()))
            return
        p = self.point(e)
        if not self.drag:
            ids = self.hits(self.mapToScene(e.position().toPoint()))
            self.hover = ids[0] if ids else None
        elif self.drag=='edit':
            r = self.rect(self.before[self.index])
            delta = p-self.start
            l,rt,t,b = self.edge
            if l or rt or t or b:
                if l: r.setLeft(min(p.x(),r.right()-1))
                elif rt: r.setRight(max(p.x(),r.left()+1))
                if t: r.setTop(min(p.y(),r.bottom()-1))
                elif b: r.setBottom(max(p.y(),r.top()+1))
            else:
                r.translate(max(-r.left(),min(delta.x(),self.W-r.right())),
                            max(-r.top(),min(delta.y(),self.H-r.bottom())))
            if delta.manhattanLength()*self.transform().m11()>2:
                box = self.h.boxes[self.index]
                box.xywh = self.coords(r.intersected(self.sceneRect()))
                box.changed = True
            else:
                self.h.boxes = deepcopy(self.before)
        else:
            self.end = p
        self.viewport().update()

    def coords(self,r):
        return (r.center().x()/self.W,r.center().y()/self.H,r.width()/self.W,r.height()/self.H)

    def mouseReleaseEvent(self,e):
        self.pointer = e.position().toPoint()
        h = self.h
        mode,self.drag = self.drag,None
        if mode=='edit':
            h.commit(self.before)
        elif mode in ('draw','area'):
            r = QRectF(self.start,self.point(e)).normalized()
            if mode=='area':
                h.select({i for i,b in enumerate(h.boxes) if r.contains(self.rect(b))})
            elif min(r.width(),r.height())>=1:
                before = deepcopy(h.boxes)
                h.boxes.append(Box(h.cid,self.coords(r)))
                h.select({len(h.boxes)-1})
                h.commit(before)
        self.viewport().update()

    def leaveEvent(self,e):
        self.pointer = None
        self.hover = None
        self.viewport().update()
        super().leaveEvent(e)

    def cancel(self):
        if self.drag=='edit':
            self.h.boxes = self.before
        self.drag = None
        self.viewport().update()
