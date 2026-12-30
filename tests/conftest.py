from .samples import RAW
import os, re
from pathlib import Path
import pytest
from PySide6.QtTest import QTest
from quicklabel.main import *

@pytest.fixture
def window(tmp_path,qtbot):
    font = Path(os.environ.get('SystemRoot', 'C:/Windows'))/'Fonts/msyh.ttc'
    if font.is_file():
        QFontDatabase.addApplicationFont(str(font))
    w = Window(tmp_path/'config.json')
    w.warn = lambda s:pytest.fail(str(s))
    qtbot.addWidget(w)
    w.show()
    w.activateWindow()
    w.setnames(['left_hand','right_hand'])
    yield w
    w.dirty = False
    w.pool.waitForDone()

@pytest.fixture
def loaded(window,tmp_path,qtbot):
    w = window
    folder = tmp_path/'图片 01'
    src = tmp_path/'labels'
    folder.mkdir()
    src.mkdir()
    for name in ['a','b']:
        im = QImage(800,600,QImage.Format_RGB32)
        im.fill(QColor('#777'))
        im.save(str(folder/(name+'.png')))
        (src/(name+'.txt')).write_bytes(RAW)
    w.directory('src',src)
    w.directory('folder',folder)
    qtbot.waitUntil(lambda:w.ready)
    return w
