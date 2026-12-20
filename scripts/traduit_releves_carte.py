#!/usr/bin/env python3
"""Pose la version anglaise (releve_carte_en) des notes « Position relevée sur la carte ».

La fiche d'un point de route dit de quel repère de la carte de 1814 vient sa
position (releve_carte) ; le site anglais affiche releve_carte_en. Une note
sans traduction arrête le script : il faut l'ajouter ci-dessous. Les nombres
sont comparés d'une langue à l'autre.

    python3 scripts/traduit_releves_carte.py            # simulation
    python3 scripts/traduit_releves_carte.py --ecrire

À relancer après calage_flinders.py ou integre_carte_flinders.py, puis recopier
la route dans l'autre site (FrenchNamesAustralia/scripts/synchro_flinders.sh).
"""
import json
import os
import re
import sys

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEOJSON = os.path.join(RACINE, 'data', 'flinders_parcours.geojson')

CARTE_FR = "position relevée sur la carte générale que Flinders a dressée en 1814, "
CARTE_EN = "position taken from the general chart Flinders drew up in 1814, "
FIN_FR = (". Lue sur la gravure et non observée : le géoréférencement la restitue "
          "à une douzaine de kilomètres près")
FIN_EN = (". Read from the engraving, not observed: georeferencing places it "
          "to within about twelve kilometres")

# Notes entières.
ENTIERES = {
    CARTE_FR + "au point de midi qui correspond à cette journée dans la suite des repères de la route":
        CARTE_EN + "at the noon point that corresponds to this day in the sequence of marks along the track",
    CARTE_FR + "au point de midi non daté qui correspond à cette journée dans la suite des repères de la route":
        CARTE_EN + "at the undated noon point that corresponds to this day in the sequence of marks along the track",
    "position de midi du récit, latitude corrigée : le texte imprime 35° 0' 25\" mais relève l'île de "
    "l'Observatoire à 6 milles au N. 37 W., ce qui place le navire par 34° 0' 25\" S ; longitude "
    "121° 49' 45\" E inchangée. Le navire mouilla le soir à Lucky Bay":
        "noon position from the narrative, latitude corrected: the text prints 35° 0' 25\" but gives the bearing of "
        "Observatory Island as N. 37 W., 6 miles off, which places the ship in 34° 0' 25\" S; longitude "
        "121° 49' 45\" E unchanged. The ship anchored that evening in Lucky Bay",
}

# Ce que la note dit du repère daté, entre le tiret et la phrase finale.
LIEUX = {
    "sur la route venue du Cap de Bonne-Espérance, contre le bord ouest de la carte":
        "on the track from the Cape of Good Hope, against the western edge of the chart",
    "au sud de Port Lincoln, vers l'île Thistle": "south of Port Lincoln, towards Thistle Island",
    "à l'est du cap Northumberland": "east of Cape Northumberland",
    "au large de l'île Montague": "off Montague Island",
    "au large de Botany Bay": "off Botany Bay",
    "côte de Nouvelle-Galles du Sud, au nord du cap Hawke": "coast of New South Wales, north of Cape Hawke",
    "au nord de Double Island Point, sous Indian Head": "north of Double Island Point, below Indian Head",
    "à l'est du détroit de Torrès, vers les Eastern Fields": "east of Torres Strait, towards the Eastern Fields",
    "au sud du cap York, à la sortie du détroit": "south of Cape York, on leaving the strait",
    "cote nord, au large de la terre d'Arnhem": "north coast, off Arnhem Land",
    "mer de Timor, au nord des iles Melville et Bathurst": "Timor Sea, north of Melville and Bathurst Islands",
    "mer de Timor, dans la route de Coupang, ou l'Investigator mouille le 31 mars":
        "Timor Sea, on the way to Coupang, where the Investigator anchored on 31 March",
    "quatre jours apres avoir quitte Coupang, cap au sud-ouest": "four days after leaving Coupang, heading south-west",
    "au large de la cote nord-ouest": "off the north-west coast",
    "au large, la route s'ecarte de la terre vers le sud-ouest":
        "offshore, the track bearing away from the land to the south-west",
    "plein ocean ; le recit donne le 26 une position voisine (104,9 E / 20,6 S)":
        "open ocean; the narrative gives a nearby position on the 26th (104.9 E / 20.6 S)",
    "plein ocean, au large de la cote occidentale": "open ocean, off the western coast",
    "point le plus occidental de la route de retour": "westernmost point of the return track",
    "au sud-ouest du cap Leeuwin": "south-west of Cape Leeuwin",
    "sud de la Nouvelle-Hollande, au large de la cote": "south of New Holland, off the coast",
    "traversee du Grand Golfe australien": "crossing the Great Australian Bight",
    "approche de la terre de Van Diemen": "approaching Van Diemen’s Land",
    "au sud-est de la terre de Van Diemen ; le recit donne le 30 une position voisine":
        "south-east of Van Diemen’s Land; the narrative gives a nearby position on the 30th",
    "detroit de Bass, la gravure porte ici « To Port Jackson »":
        "Bass Strait, where the engraving reads “To Port Jackson”",
    "trois jours apres l'appareillage de Port Jackson, au large":
        "three days after sailing from Port Jackson, offshore",
    "au large ; la gravure grave « 1802 » par erreur, le Porpoise appareille en 1803":
        "offshore; the engraving reads “1802” in error, as the Porpoise sailed in 1803",
    "le Porpoise y touche le 17 août à neuf heures et demie du soir et s'y perd avec le Cato. Le repère "
    "porte le lieu et non un quantième ; il est daté ici du 18, au matin duquel les naufragés sont sur le "
    "banc de sable, la position de midi du 17 étant donnée par Flinders lui-même (23° 22' S, 155° 34' E)":
        "the Porpoise struck there at half past nine in the evening on 17 August and was lost along with the Cato. The mark "
        "gives the place rather than a date; it is dated here to the 18th, the morning when the castaways were on the "
        "sandbank, as Flinders himself gives the noon position for the 17th (23° 22' S, 155° 34' E)",
    "mer de Corail, trois jours apres avoir quitte Wreck Reef": "Coral Sea, three days after leaving Wreck Reef",
    "approche du detroit de Torres": "approaching Torres Strait",
    "mer d'Arafura, contre le raccord des deux feuilles": "Arafura Sea, against the join between the two sheets",
    "mer de Timor": "Timor Sea",
    "au large de Timor ; la Cumberland relache a Coupang": "off Timor; the Cumberland put in at Coupang",
    "ocean Indien, cap a l'ouest vers l'Ile de France": "Indian Ocean, heading west for the Ile de France",
}

REPERE = re.compile(re.escape(CARTE_FR) + r"au repère qu'il y a (daté|nommé) « (.+?) » — (.+)"
                    + re.escape(FIN_FR), re.S)


def traduit(note):
    anglais = ENTIERES.get(note)
    if anglais is None:
        m = REPERE.fullmatch(note)
        if not m or m[3] not in LIEUX:
            raise SystemExit('Note sans traduction : %s' % note)
        verbe = 'dated' if m[1] == 'daté' else 'named'
        anglais = '%sat the mark he %s “%s” — %s%s' % (CARTE_EN, verbe, m[2], LIEUX[m[3]], FIN_EN)
    if sorted(re.findall(r'\d+', note)) != sorted(re.findall(r'\d+', anglais)):
        raise SystemExit('Nombres différents :\n  %s\n  %s' % (note, anglais))
    return anglais


def main():
    with open(GEOJSON, encoding='utf-8') as f:
        geo = json.load(f)
    total = poses = 0
    for point in geo['features']:
        p = point['properties']
        if not p.get('releve_carte'):
            continue
        total += 1
        anglais = traduit(p['releve_carte'])
        if p.get('releve_carte_en') != anglais:
            p['releve_carte_en'] = anglais
            poses += 1
    print('%d notes, %d traductions posées ou refaites' % (total, poses))
    if '--ecrire' in sys.argv:
        with open(GEOJSON, 'w', encoding='utf-8') as f:
            json.dump(geo, f, ensure_ascii=False)
    else:
        print('(simulation — relancer avec --ecrire)')


if __name__ == '__main__':
    main()
