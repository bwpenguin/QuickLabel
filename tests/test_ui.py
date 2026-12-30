from .samples import RAW
import os, re
from pathlib import Path
import pytest
from PySide6.QtTest import QTest
from quicklabel.main import *



def test_repeated_navigation(loaded,qtbot):
    w = loaded
    for i in range(15):
        w.list.setCurrentRow((i+1)%2)
    qtbot.waitUntil(lambda:w.ready)
    assert w.rel.name=='b.png'
    assert w.doc.encode(w.boxes)==RAW

def test_design_and_settings(loaded,qtbot,monkeypatch):
    w = loaded
    assert not w.windowIcon().isNull()
    for dark,width in [(False,1440),(True,1280),(True,960)]:
        w.resize(width,760)
        w.theme(dark)
        QApplication.processEvents()
        assert w.width()==width
        assert len(w.tools)==14
        assert all(t.toolButtonStyle()==Qt.ToolButtonTextBesideIcon and t.text()==t.defaultAction().text() for t in w.tools)
        assert all(t.geometry().right()<w.width() for t in w.tools)
        assert len({t.y() for t in w.tools})==1
        assert all(t.height()==27 and t.width()>=t.fontMetrics().horizontalAdvance(t.text())+25 for t in w.tools)
        assert all(t.isVisible() and not t.icon().isNull() for t in w.tools)
    shown = []
    for cls in (Keys,Categories):
        monkeypatch.setattr(cls,'exec',lambda self:shown.append(type(self)))
    for t in w.tools[-2:]:
        t.click()
    assert shown==[Keys,Categories]
    assert '自动保存' in w.save_state.text()
    w.checks['auto'].setChecked(False)
    assert '手动保存' in w.save_state.text()


def test_side_rows(loaded,qtbot):
    w = loaded
    assert w.types.item(0).data(Qt.UserRole)==(0,'ID 0')
    assert w.types.item(1).data(Qt.UserRole)==(1,'ID 1')
    assert '快捷键 1' in w.types.item(0).toolTip()
    w.cfg.setdefault('keys',{})['class_0']=['F7']
    w.bind()
    assert w.types.item(0).data(Qt.UserRole)==(0,'ID 0')
    assert '快捷键 F7' in w.types.item(0).toolTip()
    assert w.targets.item(0).data(Qt.UserRole)==(0,'240 × 240')
    for view,i in [(w.targets,1),(w.types,1)]:
        qtbot.mouseClick(view.viewport(),Qt.LeftButton,pos=view.visualItemRect(view.item(i)).center())
    assert w.sel=={1}
    assert [b.cid for b in w.boxes]==[0,1]
    assert w.targets.item(1).text()=='right_hand'
