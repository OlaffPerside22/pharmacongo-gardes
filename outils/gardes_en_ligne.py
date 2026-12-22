"""Construit le fichier des gardes publie en ligne (gardes.json) a partir de
la liste hebdomadaire de Pointe-Noire (pharmagarde.cg, au format JSON ci-dessous).

Entree : {"semaine_debut","semaine_fin","pharmacies":[{"nom","arrondissement","adresse","telephone"}]}
Usage  : python3 scripts/gardes_en_ligne.py liste.json [ajouts.json ...] > gardes.json
Les fichiers d'ajouts ont le meme format (pharmacies d'une autre source pour la meme semaine).
Les semaines deja presentes dans --ancien sont conservees (4 dernieres semaines).
"""
import json, re, sys, unicodedata, argparse, datetime, pathlib

ICI = pathlib.Path(__file__).resolve().parent
ANNUAIRE = ICI / 'annuaire-pointe-noire.json'
CENTRES = {'Lumumba': (-4.7870, 11.8610), 'Mvoumvou': (-4.7950, 11.8740), 'Tié-Tié': (-4.7780, 11.8790),
           'Loandjili': (-4.7610, 11.8930), 'Mongo-Mpoukou': (-4.7700, 11.9050), 'Ngoyo': (-4.8060, 11.8900),
           'Tchiamba-Nzassi': (-4.9200, 12.0300)}
# Noms ecrits differemment selon les sources -> nom de l'annuaire DPM
ALIAS = {'shekyna': 'schekina', 'ebenezer': 'benezer', 'ebenezer2': 'benezer', 'loandjili': 'rondpointloandjili',
         'delhopital': 'delhopitalcoeurjoyeux', 'delabase': 'avenuedelabase', 'ducentreville': 'centreville',
         'pharmalife': 'pharmalife', 'julyo': 'julyd', 'ngoyopeage': 'ngoyopeage', 'rigobertmarie': 'rigobertetmarie',
         'rigobert': 'rigobertetmarie', 'agape': 'agape', 'marchecotemateve': 'marchecotemateve',
         'delafoire': 'lafoire', 'roidesrois': 'roisdesrois', 'saintmichel': 'nouvellephciestmichelarchange'}
COMBINES = {'terminustimo': ['terminus', 'timo'], 'rigobertmkb418': ['rigobertetmarie', 'mkb418']}


def brut(s):
    s = unicodedata.normalize('NFKD', s.lower().replace('œ', 'oe')).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]', '', s)


def cle(s):
    s = s.replace('œ', 'oe').replace('Œ', 'Oe')
    s = unicodedata.normalize('NFKD', s.lower()).encode('ascii', 'ignore').decode()
    s = re.sub(r'^(pharmacie|phcie)\s+', '', s.strip())
    s = re.sub(r'[^a-z0-9]', '', s.replace('&', 'et'))
    return ALIAS.get(s, s)


def arrondissement(a):
    k = brut(a).replace('mpoukou', 'poukou')
    for nom in CENTRES:
        if brut(nom).replace('mpoukou', 'poukou') in k:
            return nom
    if 'mvou' in k: return 'Mvoumvou'
    if 'tchiamba' in k or 'nzassi' in k: return 'Tchiamba-Nzassi'
    return ''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('listes', nargs='+')
    ap.add_argument('--ancien', help='gardes.json deja publie (pour garder les semaines precedentes)')
    ap.add_argument('--source', default='pharmagarde.cg (saisi depuis les affiches terrain)')
    a = ap.parse_args()
    annuaire = [p for p in json.load(open(ANNUAIRE, encoding='utf-8'))['pharmacies']
                if p['ville'] == 'Pointe-Noire']
    par_cle = {}
    for p in annuaire:
        par_cle.setdefault(cle(p['nom']), []).append(p)

    def trouver(k, arr):
        c = par_cle.get(k, [])
        if len(c) > 1 and arr: c = [p for p in c if p['arrondissement'] == arr] or c
        return c[0] if c else None

    listes = [json.load(open(f, encoding='utf-8')) for f in a.listes]
    debut, fin = listes[0]['semaine_debut'], listes[0]['semaine_fin']
    items, vus = [], set()
    for liste in listes:
        if liste['semaine_debut'] != debut: sys.exit(f'Semaines differentes : {liste["semaine_debut"]} / {debut}')
        for x in liste['pharmacies']:
            arr = arrondissement(x.get('arrondissement', ''))
            k = cle(x['nom'])
            for kk in COMBINES.get(k, [k]):
                p = trouver(kk, arr)
                tel = (x.get('telephone') or '').replace('+242', '').strip()
                it = {'id': p['id'] if p else 'pn-' + kk, 'horaire': '24h/24'}
                if it['id'] in vus: continue
                vus.add(it['id'])
                if not p:
                    la, ln = CENTRES.get(arr, (-4.7780, 11.8640))
                    nom = re.sub(r'^(Pharmacie|Phcie)\s+', '', x['nom'].strip())
                    it.update(nom=nom, arrondissement=arr, lat=la, lng=ln)
                if x.get('adresse'): it['adresse'] = x['adresse']
                if tel and len(re.sub(r'\D', '', tel)) == 9: it['tel'] = [tel]
                items.append(it)
    semaine = {'ville': 'Pointe-Noire', 'debut': debut, 'fin': fin, 'groupe': '', 'source': a.source, 'pharmacies': items}
    semaines = []
    if a.ancien and pathlib.Path(a.ancien).exists():
        semaines = [s for s in json.load(open(a.ancien, encoding='utf-8'))['semaines']
                    if not (s['ville'] == 'Pointe-Noire' and s['debut'] == debut)]
    semaines.append(semaine)
    semaines = sorted(semaines, key=lambda s: (s['ville'], s['debut']))
    limite = (datetime.date.fromisoformat(debut) - datetime.timedelta(days=28)).isoformat()
    semaines = [s for s in semaines if s['fin'] >= limite]
    out = {'maj': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'),
           'note': "Fichier lu par l'application PharmaCongo a chaque demarrage. Ne pas renommer.",
           'semaines': semaines}
    json.dump(out, sys.stdout, ensure_ascii=False, indent=1)
    print(f'{len(items)} pharmacies, dont {sum(1 for i in items if "nom" in i)} absentes de l\'annuaire', file=sys.stderr)


main()
