#!/usr/bin/env python3
"""Exercise actual pkg-expanded hooks against private catalogs; install nothing.

Run on FreeBSD as an unprivileged user with pkg and xmlcatmgr on PATH:
  python3 test_xmlcatmgr_keyword_native.py /path/to/xmlcatmgr.ucl /new/workdir
The work directory and every failure log are retained.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys


def main():
    assert os.uname().sysname == 'FreeBSD' and os.geteuid() != 0
    keyword = Path(sys.argv[1]).resolve()
    work = Path(sys.argv[2]).resolve()
    work.mkdir(mode=0o700)  # A fresh namespace is mandatory.
    prefix = work / 'prefix'
    env = dict(os.environ, PKG_ROOTDIR='', PKG_PREFIX=str(prefix),
               PLIST_KEYWORDS_DIR=str(work / 'Keywords'),
               PKG_DBDIR=str(work / 'pkgdb'))
    for name in ['Keywords', 'pkgdb', 'metadata', 'stage', 'packages']:
        (work / name).mkdir()
    (work / 'Keywords/xmlcatmgr.ucl').write_bytes(keyword.read_bytes())
    manifest = dict(name='private-xmlcatmgr-keyword-test', version='1',
                    origin='local/private-xmlcatmgr-keyword-test',
                    comment='Private keyword regression fixture',
                    desc='No package installation or upgrade is performed',
                    maintainer='nobody@example.invalid',
                    www='https://example.invalid/', prefix=str(prefix),
                    arch='FreeBSD:16:' + os.uname().machine)
    (work / 'metadata/+MANIFEST').write_text(json.dumps(manifest))
    # Short identifiers expose pkg's expansion of printf's percent-s to size.
    (work / 'plist').write_text('@xmlcatmgr /x.xml\n@xmlcatmgr /s\n')
    for name in ['x.xml', 's']:
        (work / 'stage' / name).write_text('private test fixture\n1234\n')

    def run(label, args, expected=0):
        result = subprocess.run([str(x) for x in args], env=env,
                                capture_output=True, timeout=30)
        (work / (label + '.stdout')).write_bytes(result.stdout)
        (work / (label + '.stderr')).write_bytes(result.stderr)
        assert result.returncode == expected, (label, result.returncode, expected)
        return result.stdout.decode()

    run('create-package', ['pkg', 'create', '-m', work / 'metadata', '-p',
        work / 'plist', '-r', work / 'stage', '-o', work / 'packages', '-T1'])
    package, = (work / 'packages').glob('*.pkg')
    data = json.loads(run('manifest', ['tar', '-xOf', package, '+MANIFEST']))
    for name in ['post-install', 'post-deinstall']:
        (work / (name + '.sh')).write_text(data['scripts'][name])
    xml = prefix / 'share/xml/catalog.ports'
    sgml = prefix / 'share/sgml/catalog.ports'
    xml.parent.mkdir(parents=True)
    sgml.parent.mkdir(parents=True)
    xm = ['xmlcatmgr', '-c', xml]
    sm = ['xmlcatmgr', '-sc', sgml]
    run('create-xml', xm + ['create'])
    run('create-sgml', sm + ['create'])
    run('user-xml', xm + ['add', 'public', 'user-public', 'user.ent'])
    run('user-sgml', sm + ['add', 'PUBLIC', 'user-public', 'user.ent'])
    install = ['/bin/sh', work / 'post-install.sh']
    run('install', install)

    def snapshot():
        return [(hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns,
                 p.stat().st_mode, p.stat().st_uid, p.stat().st_gid)
                for p in [xml, sgml]]

    before = snapshot()
    run('repeat-install', install)
    assert before == snapshot(), 'Repeated registration changed a catalog'
    run('remove-type', xm + ['remove', 'nextCatalog', '/x.xml'])
    run('same-id-user', xm + ['add', 'public', '/x.xml', 'same-id.ent'])
    run('restore-type', install)
    entries = run('shared-id', xm + ['lookup', '/x.xml'])
    assert 'public ' in entries and 'nextCatalog ' in entries
    healthy = xml.read_bytes()
    (work / 'healthy.xml').write_bytes(healthy)
    xml.write_text('<broken')
    bad = snapshot()
    run('malformed', install, expected=1)
    assert bad == snapshot(), 'Malformed input changed catalog state'
    xml.write_bytes(healthy)
    run('recovery', install)
    run('deinstall', ['/bin/sh', work / 'post-deinstall.sh'])
    assert 'user.ent' in run('preserved-xml', xm + ['lookup', 'user-public'])
    assert 'user.ent' in run('preserved-sgml', sm + ['lookup', 'user-public'])
    entries = run('preserved-same-id', xm + ['lookup', '/x.xml'])
    assert 'public ' in entries and 'nextCatalog ' not in entries
    run('removed-sgml', sm + ['lookup', '/s'], expected=1)
    print('PASS: generated XML/SGML hooks, repetition, typed repair, errors, and user entries')


if __name__ == '__main__':
    main()
