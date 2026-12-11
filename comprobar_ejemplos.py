#!/usr/bin/env python3
"""Pruebas de regresión: convierte los diagramas de ejemplo/ y comprueba el .vsdx.

    python comprobar_ejemplos.py               comprobar contra ejemplo/esperado.json
    python comprobar_ejemplos.py --actualizar  guardar los valores actuales como esperados
                                               (solo después de revisar el resultado en Visio)
    python comprobar_ejemplos.py tarjetas      solo los ejemplos cuyo nombre contiene «tarjetas»

Para cada ejemplo comprueba que convierte sin error, que los avisos son exactamente
los esperados y, en cada página del .vsdx (todas las pestañas unidas en uno):
  - que el XML es válido y no hay imágenes enlazadas que falten en el paquete;
  - el número de formas, grupos, flechas pegadas (<Connect>) e imágenes;
  - las sombras (ShdwPattern, ShapeShdwBlur), las sangrías de párrafo (IndFirst > 0)
    y los textos girados (Angle distinto de 0).

No descarga iconos (DRAWIO2VISIO_NO_DOWNLOAD=1), para que el resultado no dependa
de la red. Código de salida: 0 si todo coincide, 1 si algo cambia.
"""
import json, os, re, subprocess, sys, tempfile, zipfile
import xml.dom.minidom

HERE = os.path.dirname(os.path.abspath(__file__))
EJ = os.path.join(HERE, 'ejemplo')
ESPERADO = os.path.join(EJ, 'esperado.json')


def medir_pagina(z, n, names):
    x = z.read(n).decode('utf-8')
    xml.dom.minidom.parseString(x)                     # XML válido (lanza si no)
    rels = 'visio/pages/_rels/%s.rels' % n.split('/')[-1]
    rotas = 0
    if rels in names:
        for t in re.findall(r'Target=["\']\.\./media/([^"\']+)', z.read(rels).decode('utf-8')):
            rotas += ('visio/media/' + t) not in names
    angles = [float(v) for v in re.findall(r'<Cell N="Angle" V="([^"]*)"', x)]
    return {
        'formas': len(re.findall(r'<Shape ID=', x)),
        'grupos': x.count('Type="Group"'),
        'flechas_pegadas': len(re.findall(r'<Connect ', x)) // 2,
        'imagenes': x.count('<ForeignData'),
        'sombras': x.count('<Cell N="ShdwPattern" V="1"'),
        'sombras_difuminadas': x.count('<Cell N="ShapeShdwBlur"'),
        'sangrias': len([v for v in re.findall(r'<Cell N="IndFirst" V="([^"]*)"', x) if float(v) > 0]),
        'textos_girados': len([a for a in angles if abs(a) > 1e-6]),
        'imagenes_rotas': rotas,
    }


def convertir(drawio, tmp):
    out = os.path.join(tmp, os.path.splitext(os.path.basename(drawio))[0] + '.vsdx')
    env = dict(os.environ, DRAWIO2VISIO_NO_DOWNLOAD='1', PYTHONIOENCODING='utf-8')
    r = subprocess.run([sys.executable, os.path.join(HERE, 'convert.py'), drawio, out, '--overwrite',
                        '--no-update-check', '--workdir', os.path.join(tmp, 'wk')],
                       capture_output=True, text=True, encoding='utf-8', errors='replace', env=env)
    salida = (r.stdout or '') + (r.stderr or '')
    avisos = sorted({re.sub(r'\s+', ' ', l.strip()) for l in salida.splitlines() if l.strip().startswith('AVISO')})
    res = {'avisos': avisos, 'paginas': []}
    if r.returncode != 0 or not os.path.exists(out):
        res['error'] = salida.strip()[-1500:]
        return res
    with zipfile.ZipFile(out) as z:
        names = set(z.namelist())
        pags = sorted((n for n in names if re.match(r'visio/pages/page\d+\.xml$', n)),
                      key=lambda n: int(re.search(r'(\d+)\.xml$', n).group(1)))
        res['paginas'] = [medir_pagina(z, n, names) for n in pags]
    return res


def main(argv):
    actualizar = '--actualizar' in argv
    filtro = [a for a in argv if not a.startswith('--')]
    esperado = json.load(open(ESPERADO, encoding='utf-8')) if os.path.exists(ESPERADO) else {}
    ejemplos = sorted(f for f in os.listdir(EJ) if f.endswith('.drawio') and (not filtro or any(t in f for t in filtro)))
    fallos = 0
    with tempfile.TemporaryDirectory() as tmp:
        for f in ejemplos:
            print('-> %s' % f, flush=True)
            res = convertir(os.path.join(EJ, f), os.path.join(tmp, f))
            if 'error' in res:
                print('   ERROR al convertir:\n' + res['error'])
                fallos += 1
                continue
            for k, p in enumerate(res['paginas'], 1):
                if p['imagenes_rotas']:
                    print('   página %d: %d imagen(es) enlazadas que no están en el .vsdx' % (k, p['imagenes_rotas']))
                    fallos += 1
            if actualizar:
                esperado[f] = res
                print('   guardado: %d página(s)' % len(res['paginas']))
                continue
            exp = esperado.get(f)
            if exp is None:
                print('   sin valores esperados (ejecuta con --actualizar tras revisarlo en Visio)')
                fallos += 1
                continue
            dif = []
            if res['avisos'] != exp['avisos']:
                dif += ['avisos: %s (esperado %s)' % (res['avisos'], exp['avisos'])]
            if len(res['paginas']) != len(exp['paginas']):
                dif += ['páginas: %d (esperado %d)' % (len(res['paginas']), len(exp['paginas']))]
            for k, (p, e) in enumerate(zip(res['paginas'], exp['paginas']), 1):
                for key in e:
                    if p.get(key) != e[key]:
                        dif += ['página %d, %s: %s (esperado %s)' % (k, key, p.get(key), e[key])]
            if dif:
                fallos += 1
                print('   DIFERENCIAS:\n     ' + '\n     '.join(dif))
            else:
                print('   bien (%s)' % ', '.join('%d formas' % p['formas'] for p in res['paginas']))
    if actualizar:
        with open(ESPERADO, 'w', encoding='utf-8') as fh:
            json.dump(esperado, fh, ensure_ascii=False, indent=1)
            fh.write('\n')
        print('\nValores esperados guardados en %s' % os.path.relpath(ESPERADO, HERE))
        return 1 if fallos else 0
    print('\n%d ejemplo(s), %d con diferencias' % (len(ejemplos), fallos))
    return 1 if fallos else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
