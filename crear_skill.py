#!/usr/bin/env python3
"""Genera la skill «drawio-a-visio» de Claude con los scripts actuales del repo.

    python crear_skill.py                 -> drawio-a-visio.zip en esta carpeta
    python crear_skill.py C:/ruta/x.zip   -> en la ruta indicada

El zip contiene drawio-a-visio/SKILL.md (de skill/SKILL.md) y drawio-a-visio/scripts/
con el conversor. Se sube en claude.ai (Ajustes → Capacidades → Skills). Vuelve a
generarlo y subirlo cada vez que cambie la versión (fichero VERSION).
"""
import os, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = ['convert.py', 'setup_env.py', 'drawio_headless.mjs', 'flatten_for_visio.py',
           'post_vsdx.py', 'merge_vsdx.py', 'VERSION']


def main(argv):
    dst = os.path.abspath(argv[0]) if argv else os.path.join(HERE, 'drawio-a-visio.zip')
    with open(os.path.join(HERE, 'VERSION'), encoding='utf-8') as f:
        version = f.read().strip()
    with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as z:
        z.write(os.path.join(HERE, 'skill', 'SKILL.md'), 'drawio-a-visio/SKILL.md')
        for s in SCRIPTS:
            z.write(os.path.join(HERE, s), 'drawio-a-visio/scripts/' + s)
    print('Skill drawio-a-visio %s: %s' % (version, dst))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
