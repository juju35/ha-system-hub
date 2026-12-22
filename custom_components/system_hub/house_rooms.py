"""What a room of the House plan is, from its area: its name first (in the panel's languages), else its icon.

The plan draws each room with its furniture: a bed, a bath, a car… A room nothing tells is drawn plain.
"""

from __future__ import annotations

import re
import unicodedata
from functools import lru_cache
from typing import Final

ROOM_PLAIN: Final = "plain"
_ACCENTS: Final = re.compile("[\u0300-\u036f]")
_GAPS: Final = re.compile(r"[\W_]+")


def _norm(text: str) -> str:
    """Lower case, without accents, everything that is no letter or digit as a space."""
    text = text.lower().replace("ł", "l").replace("ø", "o").replace("đ", "d")
    return _GAPS.sub(" ", _ACCENTS.sub("", unicodedata.normalize("NFD", text)))


def _words(words: str) -> re.Pattern[str]:
    """One of these words; ``word*`` also finds the longer ones, ``*word`` the words ending with it."""
    parts = [
        ("" if w.startswith("*") else r"\b")
        + re.escape(_norm(w.strip("*")).strip())
        + (r"\w*" if w.endswith("*") else r"\b")
        for w in words.split(",")
    ]
    return re.compile("|".join(parts))


# English, then the panel's other languages, for the names people give to their rooms; the first that matches
_ROOMS: Final[tuple[tuple[str, re.Pattern[str]], ...]] = (
    (
        "terrace",
        _words(
            "loggia*,veranda*,yard,outside,outdoor*,terrace,garden,patio,balcony,porch,exterieur*,dehors,terrasse,jardin,balcon,aussen,draussen,"
            "garten,balkon,exterior,terraza,balcon,esterno,terrazza,giardino,balcone,buiten,terras,tuin,varanda,terraco,"
            "exterior*,zewnatrz,taras,ogrod,spolja,napolju,terasa,basta,dvoriste,gradina,udenfor,ude,have,terrasse,utomhus,"
            "ute,altan,tradgard,отвън,тераса,градина,balcony,улица,снаружи,терраса,сад,балкон,надворі,тераса,kint,terasz,kert,"
            "erkely,vonku,zahrada,venku,zahrada,zunaj,vrt,ara,darzs,εξω,βεραντα,κηπος,μπαλκονι,споља,башта,двориште"
        ),
    ),
    ("toilet", _words("toilet*,wc,aseo,toaleta,toalett*,тоалетна,туалет,τουαλετα,gabinetto,tualete,stranisce,klo")),
    (
        "cellar",
        _words(
            "cellar,basement,boiler room,utility*,laundry,cave,sous sol,buanderie,chaufferie,cellier,*keller,"
            "waschkuche,"
            "sotano,bodega,lavadero,cantina,seminterrato,lavanderia,kelder,wasruimte,bijkeuken,porao,adega,cave,"
            "piwnica,"
            "pralnia,podrum,vesernica,pivnita,subsol,kaelder*,bryggers,kallare*,tvattstuga,мазе,изба,подвал,погреб,"
            "підвал,льох,pince,alagsor,mosokonyha,pivnica,sklep,klet,pagrabs,υπογειο,κελαρι,подрум"
        ),
    ),
    ("garage", _words("garage*,carport,garaje,garaż,garaza,garaj,гараж,garazs,garaz,garaza,garaza,γκαραζ,гаража")),
    (
        "kids",
        _words(
            "kids*,child*,nursery,bunk*,enfant*,bebe,dortoir,kinder*,ninos,infantil,bambini,cameretta,crianca*,dzieci*,"
            "decija,deca,copii,borne*,barn*,детска,детская,дитяча,gyerek*,detska,detsky,otroska,bernu,παιδικ*,дечја"
        ),
    ),
    (
        "bathroom",
        _words(
            "bath*,shower*,salle de bain*,salle d eau,douche,bad,badezimmer,gastebad,dusche,bano,"
            "bagno,badkamer,banheiro,casa de banho,lazienka,kupatilo,baie,badevaerelse,badrum,баня,ванная,"
            "ванна,furdo*,kupelna,koupelna,kopalnica,vannas*,μπανιο,купатило"
        ),
    ),
    (
        "kitchen",
        _words(
            "kitchen*,cuisine,kitchenette,*kuche,cocina,cucina,keuken,cozinha,kuchnia,kuhinja,bucatarie,kokken,"
            "kok,кухня,"
            "konyha,kuchyna,kuchyne,virtuve,κουζινα,кухиња,кухнята"
        ),
    ),
    (
        "living",
        _words(
            "living*,lounge,sitting room,dining*,salon,sejour,salle a manger,piece de vie,wohn*,esszimmer,comedor,sala,"
            "soggiorno,salotto,woonkamer,eetkamer,sala de estar,dnevna*,sufragerie,stue,vardagsrum,хол,дневна,гостиная,"
            "вітальня,nappali,obyvacka,obyvaci*,dzivojama,viesistaba,σαλονι,καθιστικο,дневни"
        ),
    ),
    (
        "office",
        _words(
            "office,study,desk,bureau,*zimmer buro,buro,arbeitszimmer,despacho,oficina,ufficio,studio,kantoor,"
            "escritorio,biuro,gabinet,kancelarija,birou,kontor,arbetsrum,кабинет,офис,кабінет,iroda,dolgozo*,pracovna,"
            "pisarna,birojs,kabinets,γραφειο,канцеларија"
        ),
    ),
    (
        "hall",
        _words(
            "hall*,entrance,entry,corridor,stairs,landing,entree,couloir,escalier,palier,flur,diele,eingang,treppe,"
            "entrada,pasillo,ingresso,corridoio,gang,trap,corredor,przedpokoj,korytarz,hodnik,predsoblje,hol,"
            "entre,gang,"
            "trappa,коридор,антре,прихожая,передпокій,eloszoba,folyoso,chodba,predsien,predsin,gaitenis,προθαλαμος,"
            "διαδρομος,ходник"
        ),
    ),
    (
        "bedroom",
        _words(
            "bed*,s room,guest*,chambre*,*zimmer,dormitorio,habitacion,camera*,slaapkamer,quarto,sypialnia,soba,"
            "spavaca,dormitor,sovevaerelse,sovrum,спалня,спальня,halo*,spalna,loznice,spalnica,gulamistaba,υπνοδωματιο,"
            "κρεβατοκαμαρα,спаваћа"
        ),
    ),
)
# The icon of the area, when its name says nothing (or only "bedroom": a child's icon draws bunk beds)
_ICONS: Final[tuple[tuple[str, re.Pattern[str]], ...]] = (
    ("kids", re.compile("baby|child|teddy|toy|bunk")),
    ("bedroom", re.compile("bed|sleep")),
    ("toilet", re.compile("toilet|paper-roll")),
    ("bathroom", re.compile("bath|shower")),
    ("kitchen", re.compile("fridge|stove|pot|silverware|countertop|chef|kettle|coffee")),
    ("living", re.compile("sofa|television|fireplace|table-furniture")),
    ("office", re.compile("desk|laptop|chair-rolling|briefcase|monitor")),
    ("garage", re.compile("garage|car(?:-|$)")),
    ("cellar", re.compile("washing|tumble|bottle|barrel|home-floor-b|water-boiler")),
    ("terrace", re.compile("balcony|flower|tree|grass|outdoor|pool|grill|sprout|umbrella-beach|terrace")),
    ("hall", re.compile("door|coat|stairs|shoe|hanger")),
)


@lru_cache(maxsize=512)
def room_kind(name: str, icon: str | None) -> str:
    """The kind of a room, the furniture the plan draws in it."""
    text = _norm(name)
    kind = next((kind for kind, words in _ROOMS if words.search(text)), None)
    drawn = next((kind for kind, words in _ICONS if words.search(icon)), None) if icon else None
    if kind == "bedroom" and drawn == "kids":
        return drawn
    return kind or drawn or ROOM_PLAIN
