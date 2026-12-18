# pharmacongo-gardes

Liste hebdomadaire des pharmacies de garde lue par l'application PharmaCongo à chaque démarrage.

- `gardes.json` : le fichier lu par l'appli (ne pas renommer). Une entrée par ville et par semaine.
- `sources/` : listes brutes de chaque semaine.
- `outils/gardes_en_ligne.py` : transforme une liste brute en `gardes.json`.

Pointe-Noire : liste non officielle, recopiée chaque lundi depuis pharmagarde.cg (affiches terrain). Brazzaville vient directement du calendrier officiel de la DPM, dans l'appli.

Mise à jour :

    python3 outils/gardes_en_ligne.py sources/pointe-noire-AAAA-MM-JJ-pharmagarde.json --ancien gardes.json > nouveau.json && mv nouveau.json gardes.json
