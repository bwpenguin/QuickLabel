from .samples import RAW
import os, re
from pathlib import Path
import pytest
from PySide6.QtTest import QTest
from quicklabel.main import *



def test_mouse(loaded,qtbot):
    w = loaded
    c = w.canvas
    w.checks['lock'].setChecked(True)
    w.tool('brush')
    pt = c.mapFromScene(QPointF(200,300))
    qtbot.mouseClick(c.viewport(),Qt.RightButton,pos=pt)
    assert w.boxes[0].cid==1
    w.delete()
    assert len(w.boxes)==2
    w.tool('select')
    w.checks['lock'].setChecked(False)
    w.select({0,1})
    w.assign(1)
    assert all(b.cid==1 for b in w.boxes)
    w.delete()
    assert (w.src/'a.txt').read_bytes()==b''
    w.tool('draw')
    qtbot.mousePress(c.viewport(),Qt.LeftButton,pos=pt)
    qtbot.mouseRelease(c.viewport(),Qt.LeftButton,pos=c.mapFromScene(QPointF(400,450)))
    assert len(w.boxes)==1
    assert w.boxes[0].xywh[2]==pytest.approx(.25,abs=.005)

def test_overlap_and_hover(loaded,qtbot):
    w = loaded
    w.hovering = True
    w.boxes[1].xywh=(.25,.5,.2,.2)
    pt = w.canvas.mapFromScene(QPointF(200,300))
    assert w.canvas.hits(QPointF(200,300))==[1,0]
    qtbot.mouseMove(w.canvas.viewport(),pt)
    assert w.canvas.hover==1
    w.shorttype(1)
    assert [b.cid for b in w.boxes]==[0,1]

def test_geometry(loaded,qtbot):
    w = loaded
    c = w.canvas
    for start,end in [((200,300),(255,305)),((375,305),(410,305))]:
        a,b = [c.mapFromScene(QPointF(*p)) for p in (start,end)]
        qtbot.mousePress(c.viewport(),Qt.LeftButton,pos=a)
        qtbot.mouseMove(c.viewport(),b)
        qtbot.mouseRelease(c.viewport(),Qt.LeftButton,pos=b)
    new = Document((w.src/'a.txt').read_bytes())
    assert new.boxes[0].xywh[2]>.32
    assert new.lines[1]==RAW.decode().splitlines()[1]

def test_draw_guides(loaded,qtbot):
    w = loaded
    c = w.canvas
    v = c.viewport()
    for factor in (0,1.2):
        c.zoom(factor)
        w.tool('draw')
        point = c.mapFromScene(QPointF(360,240))
        qtbot.mouseMove(v,point)
        assert c.pointer==point
        shot = v.grab().toImage()
        assert shot.pixelColor(point)==QColor('#59ffec')
        qtbot.mousePress(v,Qt.LeftButton,pos=point)
        end = point+QPoint(50,60)
        qtbot.mouseMove(v,end)
        assert v.grab().toImage().pixelColor(end)==QColor('#59ffec')
        w.tool('select')
        assert v.grab().toImage().pixelColor(end)!=QColor('#59ffec')
        assert len(w.boxes)==2
