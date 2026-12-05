#!/usr/bin/env python3
"""Split the original Miso artwork into transparent, independently moving layers."""
from pathlib import Path
import copy
import xml.etree.ElementTree as ET

IMAGES = Path(__file__).resolve().parents[1] / 'contents/images'
NS = 'http://www.w3.org/2000/svg'
ET.register_namespace('', NS)

def write(name, nodes):
    root = ET.Element(f'{{{NS}}}svg', {'width':'160','height':'144','viewBox':'0 0 160 144'})
    root.extend(copy.deepcopy(list(nodes)))
    ET.ElementTree(root).write(IMAGES / 'rig' / (name+'.svg'), encoding='unicode')

if __name__ == '__main__':
    (IMAGES/'rig').mkdir(exist_ok=True)
    original = list(ET.parse(IMAGES/'idle.svg').getroot())
    for name, indices in {'shadow':[0], 'tail':[1], 'torso':[2,3], 'paw-left':[4], 'paw-right':[5], 'scarf':[19,21], 'scarf-tip':[20]}.items():
        write(name, [original[i] for i in indices])
    for face in ('idle','blink','curious','happy','sleep','left','right'):
        nodes = list(ET.parse(IMAGES/(face+'.svg')).getroot())
        write('head-'+face, nodes[6:-3])
