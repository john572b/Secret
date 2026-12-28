"""Regroupe les tuiles de 100 m en quatre paquets ; index.json garde pour chacune [paquet, début, longueur]."""
import json, os, sys, re
O = sys.argv[1]; I = json.load(open(f'{O}/index.json')); K = sorted(k for k in I['chunks'] if os.path.exists(f'{O}/{k}.bin'))
if len(K) == len(I['chunks']):
    tot = sum(os.path.getsize(f'{O}/{k}.bin') for k in K); B = [bytearray()]
    for k in K:
        if len(B[-1]) > tot / 4 and len(B) < 4: B.append(bytearray())
        d = open(f'{O}/{k}.bin', 'rb').read(); I['chunks'][k]['o'] = [len(B) - 1, len(B[-1]), len(d)]; B[-1] += d
    for i, b in enumerate(B): open(f'{O}/tuiles{i}.bin', 'wb').write(b)
    json.dump(I, open(f'{O}/index.json', 'w'), separators=(',', ':'))
    for k in K: os.remove(f'{O}/{k}.bin')
    print('paquets', [len(b) for b in B])
else: raise SystemExit(f'{len(K)} tuiles sur {len(I["chunks"])} : relancer l\'étape paquet')
