"""Catalogue : clé du manifeste → fonction qui décrit le modèle."""
from . import accessoires, armes, decor, ennemis, heros, lieux, soldats, tours

CATALOGUE = {
    'hero:samuel': heros.samuel,
    'enemy:gobelin': ennemis.gobelin,
    'enemy:loup': ennemis.loup,
    'enemy:brute': ennemis.brute,
    'soldier:0': soldats.milicien,
    'weapon:1': armes.arme1, 'weapon:2': armes.arme2, 'weapon:3': armes.arme3, 'weapon:3b': armes.arme3b,
    'weapon:4': armes.arme4, 'weapon:5': armes.arme5, 'weapon:6': armes.arme6, 'weapon:7': armes.arme7,
    'tower:0-0': tours.archers1, 'tower:0-1': tours.archers2, 'tower:0-2': tours.archers3,
    'tower:1-0': tours.caserne1, 'tower:2-0': tours.mages1, 'tower:3-0': tours.bombarde1,
    'decor:vallee:chene:0': decor.chene1, 'decor:vallee:chene:1': decor.chene2, 'decor:vallee:sapin:0': decor.sapin,
    'decor:vallee:buisson:0': decor.buisson, 'decor:vallee:rocher:0': decor.rocher1,
    'decor:vallee:fleurs:0': decor.fleurs, 'decor:vallee:herbe:0': decor.herbe,
    'slot:0': decor.emplacement, 'slot:1': lambda: decor.emplacement(True),
    'spawn:vallee': lieux.grotte, 'castle:vallee': lieux.chateau, 'castle:vallee:low': lambda: lieux.chateau(True),
    'castle:portcullis': lieux.herse, 'castle:flag': lieux.drapeau,
    'prop:poudre': accessoires.poudre, 'prop:camp': accessoires.camp, 'prop:mouton': accessoires.mouton,
    'prop:epee': accessoires.epee_rocher, 'prop:puits': accessoires.puits, 'prop:torche': accessoires.torche,
}
