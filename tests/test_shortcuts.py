from .samples import RAW
import os, re
from pathlib import Path
import pytest
from PySide6.QtTest import QTest
from quicklabel.main import *



def test_keys(loaded,qtbot):
    w = loaded
    w.canvas.setFocus()
    qtbot.keyClick(w.canvas,Qt.Key_Tab)
    assert w.sel=={0}
    qtbot.keyClick(w.canvas,Qt.Key_2)
    assert (w.src/'a.txt').read_bytes()==b'1'+RAW[1:]
    w.undo(False)
    assert (w.src/'a.txt').read_bytes()==RAW
    w.undo(True)
    assert w.boxes[0].cid==1
    w.checks['flip'].setChecked(True)
    w.select({1})
    w.assign(1)
    assert w.rel.stem=='a'
    qtbot.keyClick(w.canvas,Qt.Key_S)
    qtbot.waitUntil(lambda:w.ready and w.rel.stem=='b')
    w.undo(False)
    qtbot.waitUntil(lambda:w.ready and w.rel.stem=='a')
    assert [b.cid for b in w.boxes]==[1,0]

def test_settings(loaded):
    w = loaded
    d = Keys(w)
    d.rows['save'][0].setKeySequence(QKeySequence('F8'))
    assert d.apply()
    assert w.actions['save'].shortcut().toString()=='F8'
    c = Categories(w)
    c.add('cat')
    c.accept()
    assert w.names[-1]=='cat'
    w.theme(True)
