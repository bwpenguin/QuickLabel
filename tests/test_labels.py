from .samples import RAW
import os, re
from pathlib import Path
import pytest
from PySide6.QtTest import QTest
from quicklabel.main import *



def test_lossless():
    raw = b'\xef\xbb\xbf  '+RAW
    d = Document(raw)
    d.boxes[1].cid = 1
    assert d.encode(d.boxes)==raw.replace(b'0\t',b'1\t')

@pytest.mark.parametrize('data',[b'1 2 3',b'0 nan 0 .3 .4',b'-1 .4 .4 .1 .1',b'0 1 1 0 0'])
def test_invalid(data):
    with pytest.raises(ValueError):
        Document(data)

def test_classes(tmp_path):
    p = tmp_path/'data.yaml'
    p.write_text('names: {1: right, 0: left}',encoding='utf8')
    assert classes(p)==['left','right']
    p.write_text('names: [left, right]',encoding='utf8')
    assert classes(p)==['left','right']
