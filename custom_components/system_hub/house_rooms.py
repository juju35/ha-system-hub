"""What a room of the House plan is, from its area: its name first (in the panel's languages), else its icon.

The plan draws each room with its furniture: a bed, a bath, a car… A room nothing tells is drawn as a living room,
until its illustration is picked in Settings → Display.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Mapping
from functools import lru_cache
from typing import Any, Final

from .const import (
    CONF_HOUSE_BASEMENT,
    CONF_HOUSE_CARS,
    CONF_HOUSE_HIDDEN,
    CONF_HOUSE_ORDER,
    CONF_HOUSE_ROOMS,
    HOUSE_OUTSIDE,
    HOUSE_ROOM_KINDS,
)

ROOM_DEFAULT: Final = "living"
_ACCENTS: Final = re.compile("[\u0300-\u036f]")
# The letters Unicode does not take apart
_LETTERS: Final = str.maketrans({"ł": "l", "ø": "o", "đ": "d", "æ": "ae", "œ": "oe", "ß": "ss"})
_GAPS: Final = re.compile(r"[\W_]+")


def _norm(text: str) -> str:
    """Lower case, without accents, everything that is no letter or digit as a space."""
    text = text.lower().translate(_LETTERS)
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


# English, then the panel's other languages, for the names people give to their rooms; the first that matches.
# A kind can come twice: its own words early, the vague ones at the end
_ROOMS: Final[tuple[tuple[str, re.Pattern[str]], ...]] = (
    # What is done in the room comes first: "Attic bathroom" is a bathroom
    (
        "bathroom",
        _words(
            "bath*,shower*,salle de bain*,salle d eau,douche,bad,badezimmer,gastebad,dusche,bano,bagno,badkamer,"
            "banheiro,casa de banho,lazienka,kupatilo,baie,badevaerelse,badrum,баня,ванная,ванна,furdo*,kupelna,"
            "koupelna,kopalnica,vannas*,μπανιο,купатило"
        ),
    ),
    (
        "toilet",
        _words(
            "toilet*,wc,restroom,powder room,aseo,toaleta,toalett*,тоалетна,туалет,τουαλετα,gabinetto,tualete,"
            "stranisce,klo,lavabo,sanita,toalet,тоалет"
        ),
    ),
    (
        "laundry",
        _words(
            "laundry*,utility*,wash room,buanderie,lingerie,waschkuche,waschraum,hauswirtschaftsraum,lavadero,"
            "lavanderia,wasruimte,washok,bijkeuken,pralnia,vesernica,vesraj,spalatorie,bryggers,vaskerum,tvattstuga,"
            "перално,прачечная,постирочная,пральня,mosokonyha,pracovna na bielizen,pradelna,pralnica,velas mazgatava,"
            "πλυσταριο,вешерница,вешерај,lavandaria"
        ),
    ),
    # Before the kitchen: the rooms that hold it with the table and the sofa
    (
        "open_plan",
        _words(
            "open plan*,open space,great room,kitchen living,living kitchen,kitchen and living,"
            "living and kitchen,living room kitchen,piece de vie,piece a vivre,cuisine ouverte,"
            "cuisine americaine,cuisine salon,salon cuisine,cuisine sejour,sejour cuisine,wohnkuche,"
            "offene kuche,kuche wohnzimmer,wohnzimmer kuche,cocina salon,salon cocina,cocina abierta,"
            "cocina americana,cucina soggiorno,soggiorno cucina,woonkeuken,open keuken,keuken woonkamer,"
            "woonkamer keuken,sala cozinha,cozinha aberta,kuchnia salon,salon kuchnia,"
            "salon z aneksem,koekkenalrum,kokkenalrum,kok vardagsrum,konyha nappali,nappali konyha,"
            "amerikai konyha,кухня трапезария и хол,kuchyne jidelna a obyvaci pokoj,kokken spisestue og stue,"
            "wohnkuche mit essbereich,κουζινα τραπεζαρια και σαλονι,kitchen dining and living room,"
            "cocina comedor y salon,cuisine salle a manger et salon,konyha etkezo es nappali,"
            "cucina pranzo e soggiorno,virtuve edamistaba un viesistaba,keuken eet en woonkamer,"
            "kuchnia jadalnia i salon,bucatarie sufragerie si living,кухня столовая и гостиная,"
            "kuchyna jedalen a obyvacka,kuhinja jedilnica in dnevna soba,кухиња трпезарија и дневна соба,"
            "cuisine et salon,salon et cuisine,cuisine et sejour,sejour et cuisine,living room and kitchen,"
            "kuche und wohnzimmer,wohnzimmer und kuche,cocina y salon,salon y cocina,cucina e soggiorno,"
            "soggiorno e cucina,keuken en woonkamer,woonkamer en keuken,sala e cozinha,cozinha sala de estar,"
            "cozinha e sala de estar,cozinha sala de jantar e estar,"
            "kuhinja trpezarija i dnevna soba,kok matplats och vardagsrum,кухня ідальня і вітальня"
        ),
    ),
    (
        "kitchen",
        _words(
            "kitchen*,cuisine,kitchenette,*kuche,cocina,cucina,keuken,cozinha,kuchnia,kuhinja,bucatarie,kokken,kok,"
            "кухня,konyha,kuchyna,kuchyne,virtuve,κουζινα,кухиња,кухнята,kuchyn"
        ),
    ),
    (
        "games",
        _words(
            "game* room,playroom,play room,games,gaming,billiard*,salle de jeu*,spielzimmer,spielraum,sala de juegos,"
            "cuarto de juegos,sala giochi,stanza dei giochi,speelkamer,sala de jogos,pokoj gier,pokoj zabaw,"
            "igraonica,camera de joaca,spillerum,legerum,spelrum,lekrum,стая за игри,игровая,ігрова,jatekszoba,herna,"
            "igralnica,spelu istaba,δωματιο παιχνιδιων,играоница,camera de jocuri,baby foot,babyfoot,foosball"
        ),
    ),
    (
        "cinema",
        _words(
            "cinema*,home cinema,theater,theatre,theatre room,movie room,media room,home theater,salle tv,heimkino,"
            "kino,sala de cine,cine en casa,sala cinema,thuisbioscoop,bioscoop,kinowa,bioskop,biograf,hemmabio,"
            "домашно кино,кинозал,домашний кинотеатр,домашній кінотеатр,hazimozi,mozi,kinosala,domace kino,"
            "domaci kino,kinozale,σινεμα,биоскоп,hjemmebiograf,οικιακος κινηματογραφος,kinosaal,home kino"
        ),
    ),
    (
        "gym",
        _words(
            "gym*,fitness*,workout*,exercise room,salle de sport,salle de muscu*,sportraum,gimnasio,palestra,"
            "sportruimte,sportschool,academia,ginasio,silownia,teretana,sala de sport,traeningsrum,traningsrum,"
            "фитнес*,спортзал,тренажерный зал,тренажерна,edzoterem,konditerem,posilnovna,posilovna,telovadnica,"
            "trenazieru zale,γυμναστηριο,теретана"
        ),
    ),
    (
        "corridor",
        _words(
            "corridor,hallway,landing,stairs,staircase,couloir,degagement,escalier,palier,flur,treppe,treppenhaus,"
            "pasillo,escalera*,corridoio,scale,gang,trap,overloop,corredor,escadas,korytarz,schody,hodnik,stepenice,"
            "coridor,scari,trappe,korridor,trappa,коридор,стълбище,лестница,сходи,folyoso,lepcso*,chodba,schodisko,"
            "schodiste,stopnisce,gaitenis,kapnes,διαδρομος,σκαλα,σκαλες,ходник,степениште"
        ),
    ),
    (
        "office",
        _words(
            "office,study,desk,bureau,buro,arbeitszimmer,despacho,oficina,ufficio,studio,kantoor,escritorio,biuro,"
            "gabinet,kancelarija,birou,kontor,arbetsrum,кабинет,офис,кабінет,iroda,dolgozo*,pracovna,pisarna,birojs,"
            "kabinets,γραφειο,канцеларија,radna soba,радна соба"
        ),
    ),
    (
        "baby",
        _words(
            "baby*,nursery,bebe*,bebes,babyzimmer,cameretta neonato,neonato,babykamer,niemowle*,babyrum,spadbarn*,"
            "бебе*,бебешка,малыш*,младенец,немовля,babaszoba,detska izba pre babatko,babatko,miminko,dojencek,"
            "mazulis,zidaina istaba,μωρο*,беба,mazul*,dojenc*,bebu,бебу,немовля*,βρεφικ*"
        ),
    ),
    (
        "teen",
        _words(
            "teen*,ado,ados,adolescent*,jugend*,adolescente*,ragazz*,tiener*,nastolat*,tinejdzer*,adolescentin*,"
            "teenager*,tonaring*,тийнейджър*,подрост*,підліт*,kamasz*,najstnik*,pusaudz*,εφηβ*,тинејџер*,juvenil*,"
            "tinedzer*,tinedzser*,tiniszoba,tini,najstnisk*,tonar*"
        ),
    ),
    (
        "kids",
        _words(
            "kids*,child*,bunk*,enfant*,dortoir,kinder*,ninos,infantil,bambini,cameretta,crianca*,dzieci*,decija,"
            "deca,copii,borne*,barn*,детска,детская,дитяча,gyerek*,detska,detsky,otroska,bernu,παιδικ*,дечја,copil*,"
            "decja"
        ),
    ),
    (
        "guest",
        _words(
            "guest*,chambre d ami*,amis,gastezimmer,gast,gaste,invitado*,huespedes,ospiti,logeerkamer,gastenkamer,"
            "hospedes,visitas,goscinn*,gostinska,gosti,oaspeti,gaestevaerelse,gaster*,gastrum,гости,гостевая,"
            "гостьова,vendeg*,hostovska,hostia,hostinsky pokoj,pro hosty,viesu istaba,ξενων*,гостинска,goste,госте"
        ),
    ),
    (
        "bedroom",
        _words(
            "bed*,master suite,suite parental*,chambre*,dormitorio,slaapkamer,sypialnia,spavaca,dormitor,"
            "sovevaerelse,sovrum,спалня,спальня,halo*,spalna,loznice,spalnica,gulamistaba,υπνοδωματιο,κρεβατοκαμαρα,"
            "спаваћа"
        ),
    ),
    # Then where it is: a bedroom under the roof stays a bedroom
    (
        "veranda",
        _words(
            "veranda*,varanda envidracada,conservatory,sunroom,sun room,winter garden,jardin d hiver,wintergarten,"
            "jardin de invierno,giardino d inverno,wintertuin,serre,jardim de inverno,ogrod zimowy,zimski vrt,"
            "gradina de iarna,udestue,vinterhave,uterum,vintertradgard,веранда,зимна градина,зимний сад,зимовий сад,"
            "telikert,zimna zahrada,zimni zahrada,ziemas darzs,χειμερινος κηπος,зимски врт,zimska basta,зимска башта,"
            "galeria acristalada,marquise"
        ),
    ),
    (
        "balcony",
        _words(
            "balcon*,loggia*,balkon*,balcao,balkong*,altan*,balkong,балкон*,лоджия,лоджія,erkely*,balkons,μπαλκονι*,"
            "varanda*"
        ),
    ),
    (
        "pool",
        _words(
            "pool,swimming pool,hot tub,jacuzzi,piscine,schwimmbad,piscina,alberca,zwembad,basen,bazen,pool house,"
            "svommebassin,басейн,бассейн,medence,uszoda,baseins,πισινα,базен,spa,whirlpool"
        ),
    ),
    (
        "terrace",
        _words(
            "terrace,patio,porch,deck,pergola,terrasse*,terraza,porche,terrazza*,terrazzo,portico,terras,terraco,"
            "taras*,terasa,terasz*,altandack,тераса,терраса,terase,βεραντες,ταρατσα,alpendre,βεραντα,terrass,"
            "terrassen"
        ),
    ),
    (
        "facade",
        _words(
            "facade*,front yard,driveway,street,front of house,front of the house,allee,parvis,rue,devant,vorgarten,"
            "einfahrt,fassade,strasse,fachada,calle,facciata,vialetto,strada,oprit,voortuin,gevel,rua,podjazd,"
            "elewacja,ulica,fasada,prilaz,fatada,indkorsel,facade,uppfart,gata,fasad,фасада,улица,фасад,вулиця,"
            "kocsibeallo,homlokzat,utca,prijazdova cesta,prijezdova cesta,ulice,dovoz,fasade,iela,προσοψη,δρομος,"
            "house front"
        ),
    ),
    (
        "garden",
        _words(
            "garden,yard,backyard,outside,outdoor*,lawn,exterieur*,dehors,jardin*,cour,potager,aussen*,draussen,"
            "garten,hof,exterior*,jardin,patio trasero,huerto,esterno,giardino,cortile,orto,buiten*,tuin,jardim,"
            "quintal,zewnatrz,ogrod*,podworko,spolja,napolju,basta,dvoriste,gradina,curte,udenfor,ude,have,utomhus,"
            "ute,tradgard*,отвън,градина,двор,снаружи,сад,надворі,подвіря,kint,kert,udvar,vonku,zahrada,dvor,venku,"
            "zunaj,vrt,ara,darzs,pagalms,εξω,κηπος,αυλη,споља,башта,двориште"
        ),
    ),
    ("garage", _words("garage*,carport,garaje,garaz*,garaj,cochera,box auto,гараж*,garazs,γκαραζ,гаража")),
    (
        "workshop",
        _words(
            "workshop,tool shed,shed,hobby room,atelier,werkstatt,hobbyraum,bastel*,taller,cobertizo,officina,"
            "laboratorio,werkplaats,schuur,oficina mecanica,warsztat,radionica,supa,vaerksted,skur,verkstad*,"
            "hobbyrum,работилница,мастерская,майстерня,muhely,dielna,dilna,delavnica,darbnica,εργαστηριο,радионица"
        ),
    ),
    (
        "cellar",
        _words(
            "cellar,basement,boiler room,technical room,server room,storage,pantry,cave,sous sol,chaufferie,cellier,"
            "local technique,debarras,*keller,heizraum,technikraum,abstellraum,sotano,bodega,trastero,cantina,"
            "seminterrato,ripostiglio,kelder,berging,porao,adega,despensa,piwnica,kotlownia,spizarnia,podrum,ostava,"
            "pivnita,subsol,kaelder*,kallare*,forrad,мазе,изба,килер,подвал,погреб,кладовая,підвал,льох,комора,"
            "pince*,alagsor,kamra,pivnica,komora,sklep,klet,shramba,pagrabs,noliktava,υπογειο,κελαρι,αποθηκη,подрум,"
            "остава,camera tehnica"
        ),
    ),
    (
        "attic",
        _words(
            "attic,loft,grenier,combles,dachboden,speicher,dachgeschoss,atico,desvan,buhardilla,soffitta,mansarda,"
            "sottotetto,zolder,sotao,strych,poddasze,tavan,potkrovlje,loftsrum,vind,vinden,таван,чердак,мансарда,"
            "горище,padlas,povala,podkrovie,puda,podkrovi,podstresje,σοφιτα,поткровље,benini,pod"
        ),
    ),
    # The rooms people name together with a place ("garden lounge")
    (
        "living",
        _words(
            "living*,salon,салон,wohn*,soggiorno,salotto,woonkamer,sala de estar,dnevna*,camera de zi,"
            "stue,vardagsrum,хол,дневна,гостиная,вітальня,nappali,obyvacka,obyvaci*,dzivojama,viesistaba,σαλονι,καθιστικο,"
            "дневни"
        ),
    ),
    (
        "lounge",
        _words(
            "lounge,sitting room,family room,snug,sejour,stube,общая комната,загальна кімната,всекидневна,"
            "spolecenska mistnost,spolocenska miestnost,opholdsstue,tarsalgo,zitkamer,pokoj dzienny,atputas istaba,"
            "druzabni prostor,sallskapsrum"
        ),
    ),
    (
        "dining",
        _words(
            "dining*,salle a manger,esszimmer,essbereich,comedor,sala da pranzo,eetkamer,sala de jantar,jadalnia,"
            "trpezarija,sufragerie,spisestue,matsal,matrum,трапезария,столовая,їдальня,etkezo,jedalen,jidelna,"
            "jedilnica,edamistaba,τραπεζαρια,трпезарија"
        ),
    ),
    ("living", _words("sala")),
    # The words many rooms hold, last
    (
        "hall",
        _words(
            "hall*,entrance,entry,front door,foyer,mudroom,entree,vestibule,diele,eingang,entrada,recibidor,ingresso,"
            "przedpokoj,predsoblje,hol,entre,bryggers,антре,прихожая,передпокій,eloszoba,predsien,predsin,prieksnams,"
            "προθαλαμος,εισοδος,предсобље,hal,predsoba"
        ),
    ),
    ("bedroom", _words("s room,camera*,*zimmer,habitacion,quarto,soba")),
)
# The icon of the area, when its name says nothing (or only "bedroom": a child's icon draws bunk beds)
_ICONS: Final[tuple[tuple[str, re.Pattern[str]], ...]] = (
    ("baby", re.compile("baby|cradle|stroller")),
    ("kids", re.compile("child|teddy|toy|bunk")),
    ("bedroom", re.compile("bed|sleep")),
    ("toilet", re.compile("toilet|paper-roll")),
    ("bathroom", re.compile("bath|shower")),
    ("dining", re.compile("table-furniture|table-chair")),
    ("games", re.compile("gamepad|controller|billiards|dice")),
    ("cinema", re.compile("theater|projector|movie|popcorn")),
    ("gym", re.compile("dumbbell|weight-lifter")),
    ("workshop", re.compile("hammer|tools|toolbox|saw-blade|screwdriver")),
    ("attic", re.compile("home-roof")),
    ("balcony", re.compile("balcony")),
    ("pool", re.compile("pool|swim|hot-tub")),
    ("garden", re.compile("flower|potted|(?<!s)tree|grass|sprout|shovel")),
    ("terrace", re.compile("outdoor|grill|umbrella-beach|terrace")),
    ("kitchen", re.compile("fridge|stove|(?<![a-z])pot(?!ted)|silverware|countertop|chef|kettle|coffee")),
    ("living", re.compile("sofa|television|fireplace")),
    ("office", re.compile("desk|laptop|chair-rolling|briefcase|monitor")),
    ("garage", re.compile("garage|carport|car(?:-|$)")),
    ("laundry", re.compile("washing|tumble")),
    ("cellar", re.compile("bottle|barrel|home-floor-b|water-boiler")),
    ("corridor", re.compile("stairs")),
    ("hall", re.compile("door|coat|shoe|hanger")),
)


@lru_cache(maxsize=512)
def room_kind(name: str, icon: str | None, language: str | None = None) -> str | None:
    """The kind of a room, the furniture the plan draws in it; None when neither its name nor its icon tells."""
    # Slovak: without its accents, a laundry (práčovňa) reads as an office (pracovňa)
    text = _norm(re.sub(r"práčov\w*", "pralnica", name.lower()))
    kind = next((kind for kind, words in _ROOMS if words.search(text)), None)
    # An "oficina" is a workshop in Portuguese, an office in Spanish
    if (language or "").startswith("pt") and re.search(r"\boficina\b", text):
        kind = "workshop"
    drawn = next((kind for kind, words in _ICONS if words.search(icon)), None) if icon else None
    if kind == "bedroom" and drawn in ("kids", "baby"):
        return drawn
    return kind or drawn


MAX_MODEL = 80
_MODEL = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
_PAINT = re.compile(r"#?[0-9a-fA-F]{6}")


def picked_rooms(value: object) -> dict[str, str]:
    """The illustrations picked in the settings, by area; anything else in the options is left out."""
    if not isinstance(value, dict):
        return {}
    return {str(area): kind for area, kind in value.items() if kind in HOUSE_ROOM_KINDS}


def picked_cars(value: object) -> dict[str, dict[str, str]]:
    """The cars picked for the garages, by area: a car of the catalogue and its paint; anything else is left out."""
    if not isinstance(value, dict):
        return {}
    cars = {}
    for area, car in value.items():
        if not isinstance(car, dict) or set(car) - {"model", "paint"}:
            continue
        model, paint = car.get("model"), car.get("paint")
        if isinstance(paint, int):
            paint = f"{paint:06d}"  # only digits, in the YAML
        if not isinstance(model, str) or len(model) > MAX_MODEL or not _MODEL.fullmatch(model):
            continue
        if paint is not None and not (isinstance(paint, str) and _PAINT.fullmatch(paint)):
            continue
        cars[str(area)] = {"model": model, **({"paint": paint} if paint else {})}
    return cars


def drawn_rooms(options: Mapping[str, Any]) -> dict[str, Any]:
    """What the settings say of the rooms of the house, by area: anything else in the options is left out."""
    basement = options.get(CONF_HOUSE_BASEMENT)
    lists = {key: options.get(key) for key in (CONF_HOUSE_ORDER, CONF_HOUSE_HIDDEN)}
    return {
        CONF_HOUSE_ROOMS: picked_rooms(options.get(CONF_HOUSE_ROOMS)),
        CONF_HOUSE_CARS: picked_cars(options.get(CONF_HOUSE_CARS)),
        CONF_HOUSE_BASEMENT: {
            str(area): under for area, under in basement.items() if isinstance(under, bool) or under == HOUSE_OUTSIDE
        }
        if isinstance(basement, dict)
        else {},
        **{key: [str(area) for area in areas] if isinstance(areas, list) else [] for key, areas in lists.items()},
    }
