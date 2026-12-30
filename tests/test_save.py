from .samples import RAW
import os, re
from pathlib import Path
import pytest
from PySide6.QtTest import QTest
from quicklabel.main import *



def test_output(loaded,tmp_path,qtbot):
    w = loaded
    w.directory('out',tmp_path/'new')
    qtbot.waitUntil(lambda:w.ready)
    assert w.save(True)
    assert (w.out/'a.txt').read_bytes()==RAW
    w.select({1})
    w.assign(1)
    assert (w.src/'a.txt').read_bytes()==RAW
    assert read_doc(w.src,w.out,w.rel)[0].boxes[1].cid==1

def test_error(loaded,monkeypatch):
    w = loaded
    messages = []
    w.warn = messages.append
    def fail(*args):
        raise PermissionError('denied')
    monkeypatch.setattr('quicklabel.main.atomic',fail)
    w.select({1})
    w.assign(1)
    assert w.dirty and messages and (w.src/'a.txt').read_bytes()==RAW
    w.dirty = False

def test_dataset(window,qtbot,tmp_path):
    if not os.environ.get('QUICKLABEL_FIXTURES'):
        pytest.skip('optional local dataset')
    base = Path(os.environ['QUICKLABEL_FIXTURES'])
    for p in (base/'real').glob('*.txt'):
        raw = p.read_bytes()
        d = Document(raw,p)
        assert d.encode(d.boxes)==raw
        for b in d.boxes:
            b.cid=1
        assert d.encode(d.boxes)==re.sub(rb'(?m)^([ \t]*)0(?=\s)',rb'\g<1>1',raw)
    w = window
    w.directory('out',tmp_path/'test')
    w.directory('src',base/'real')
    w.directory('folder',base/'pics')
    qtbot.waitUntil(lambda:w.ready,timeout=12000)
    assert w.files
    for i,p in enumerate(w.files):
        w.list.setCurrentRow(i)
        qtbot.waitUntil(lambda:w.ready,timeout=12000)
        assert w.boxes
        w.select({0})
        w.assign(1)
        assert (w.out/p.with_suffix('.txt')).is_file()
        if i==0:
            w.grab().save(str(tmp_path/'screen.png'))


def test_focus_and_manual(loaded,qtbot):
    w = loaded
    w.checks['auto'].setChecked(False)
    w.checks['advance'].setChecked(True)
    w.select({0})
    w.assign(1)
    assert w.sel=={1} and w.dirty
    assert (w.src/'a.txt').read_bytes()==RAW
    w.search.setFocus()
    qtbot.keyClicks(w.search,'asd12')
    assert w.search.text()=='asd12' and w.dirty
    assert w.save()
