# -*- coding: utf-8 -*-
# Deploy do site para a HostGator via FTP.
# Envia apenas os arquivos que mudaram (compara tamanho com o servidor).
#
# Uso:
#   python deploy.py
#
# A senha vem da variavel de ambiente FTP_PASS. Se nao existir, o script pergunta.
#   PowerShell:  $env:FTP_PASS = "senha"; python deploy.py
#   Bash:        FTP_PASS="senha" python deploy.py

import ftplib, getpass, os, posixpath, sys

HOST  = 'ftp.queimecomelasticos.online'
USER  = 'deploy@queimecomelasticos.online'
LOCAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'queimecomelasticos.online')

PW = os.environ.get('FTP_PASS') or getpass.getpass('Senha FTP de %s: ' % USER)

if not os.path.isdir(LOCAL):
    sys.exit('ERRO: pasta do site nao encontrada: %s' % LOCAL)

print('local : %s' % LOCAL)
print('remoto: %s@%s\n' % (USER, HOST))

os.chdir(LOCAL)
f = ftplib.FTP(timeout=60)
f.connect(HOST, 21)
f.login(USER, PW)


def remote_sizes(d):
    out = {}
    try:
        for name, facts in f.mlsd(d):
            if facts.get('type') == 'file':
                out[name] = int(facts.get('size', -1))
    except Exception:
        pass
    return out


def ensure_dir(d):
    try:
        f.mkd(d)
    except ftplib.error_perm:
        pass


up = skip = 0
total_up = 0
for root, dirs, files in os.walk('.'):
    rel = os.path.relpath(root, '.').replace(os.sep, '/')
    rdir = '/' if rel == '.' else '/' + rel
    if rdir != '/':
        ensure_dir(rdir)
    sizes = remote_sizes(rdir)
    for name in sorted(files):
        lp = os.path.join(root, name)
        ls = os.path.getsize(lp)
        rp = posixpath.join(rdir, name)
        if sizes.get(name) == ls:
            skip += 1
            continue
        with open(lp, 'rb') as fh:
            f.storbinary('STOR ' + rp, fh, blocksize=65536)
        up += 1
        total_up += ls
        print('UP  %-48s %9d' % (rp, ls))
        sys.stdout.flush()

f.quit()
print('\nenviados: %d (%.1f MB) | pulados (identicos): %d' % (up, total_up / 1048576.0, skip))
