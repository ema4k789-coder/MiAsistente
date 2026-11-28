import random
import unicodedata

IDIOMAS_CON_EJERCICIOS = (
    "ingles", "portugues", "frances", "italiano",
    "catalan", "gallego", "espanol", "rumano", "guarani",
)

NIVELES = ("principiante", "intermedio", "avanzado")

_ITEMS = {}


def _normalizar(texto):
    texto = (texto or "").strip().lower()
    texto = texto.replace("’", "'").replace("`", "'")
    texto = "".join(
        c for c in unicodedata.normalize("NFD", texto)
        if unicodedata.category(c) != "Mn"
    )
    for signo in ("¿", "?", "¡", "!", ".", ",", ";", ":", "…", '"'):
        texto = texto.replace(signo, "")
    return " ".join(texto.split())


def _normalizar_guarani(texto):
    texto = (texto or "").strip().lower().replace("’", "'").replace("`", "'")
    for signo in ("¿", "?", "¡", "!", ".", ",", ";", ":", "…", '"'):
        texto = texto.replace(signo, "")
    conservar = "ãẽĩõũỹñ'"
    salida = []
    for caracter in unicodedata.normalize("NFC", texto):
        if caracter in conservar:
            salida.append(caracter)
            continue
        salida.append("".join(
            c for c in unicodedata.normalize("NFD", caracter)
            if unicodedata.category(c) != "Mn"
        ))
    return " ".join("".join(salida).split())


def _item(idioma, sufijo, nivel, enunciado, respuesta, alternativas, errores, explicacion):
    _ITEMS.setdefault(idioma, []).append({
        "id": idioma + "-" + sufijo,
        "nivel": nivel,
        "enunciado": enunciado,
        "respuesta": respuesta,
        "alternativas": alternativas,
        "errores": errores,
        "explicacion": explicacion,
    })


_item("ingles", "p1", "principiante",
      "Traducí al inglés: «Yo tengo veinte años».",
      "I am twenty years old", ["I'm twenty years old", "I am 20 years old", "I'm 20 years old"],
      {"i have twenty years old": "La edad se dice con el verbo be: I am ... years old. Con have se interpreta «poseo veinte años».",
       "i have 20 years old": "La edad se dice con el verbo be: I am ... years old."},
      "En inglés la edad usa be, no have: I am twenty years old.")
_item("ingles", "p2", "principiante",
      "Traducí al inglés: «No hay leche en la heladera».",
      "There is no milk in the fridge", ["There isn't any milk in the fridge", "There is not any milk in the fridge"],
      {"it has no milk in the fridge": "Para existencia se usa there is/there are, no it has.",
       "she has no milk in the fridge": "Para existencia se usa there is/there are."},
      "La existencia se expresa con there is (singular) o there are (plural).")
_item("ingles", "i1", "intermedio",
      "Traducí al inglés: «Ayer fui al cine».",
      "I went to the cinema yesterday", ["Yesterday I went to the cinema", "I went to the movies yesterday", "Yesterday I went to the movies"],
      {"yesterday i go to the cinema": "Con yesterday va el pasado simple: go cambia a went.",
       "yesterday i was go to the cinema": "El pasado simple de go es went; no se combina con was."},
      "Pasado simple irregular: go → went; el verbo no lleva auxiliar en afirmativa.")
_item("ingles", "i2", "intermedio",
      "Completá con la forma correcta de have: «She ___ been to London twice».",
      "has", [],
      {"have": "En tercera persona del singular (she) have cambia a has."},
      "Presente perfecto: she has + participio; have se usa con I/you/we/they.")
_item("ingles", "a1", "avanzado",
      "Traducí al inglés: «Si tuviera más tiempo, aprendería piano».",
      "If I had more time I would learn piano", ["If I had more time I would learn the piano", "If I had more time I'd learn piano"],
      {"if i would have more time i would learn piano": "Condicional 2: if + pasado simple, would + infinitivo. Nunca «if I would have».",
       "if i had more time i will learn piano": "El resultado del condicional 2 lleva would, no will."},
      "Condicional 2: if + past simple (had), would + verbo base (learn).")
_item("ingles", "a2", "avanzado",
      "Elegí la opción correcta: «The news ___ surprising» (is/are).",
      "is", [],
      {"are": "News es un sustantivo incontable y singular en inglés: the news is."},
      "Aunque termine en -s, news es singular incontable.")
_item("portugues", "p1", "principiante",
      "Traducí al portugués: «Yo tengo un libro».",
      "Eu tenho um livro", ["Tenho um livro"],
      {"eu tenho um libro": "«Libro» en portugués es livro, con v; y el artículo masculino es um."},
      "Artículo indefinido masculino um; livro se escribe con v.")
_item("portugues", "p2", "principiante",
      "Traducí al portugués: «Ella es mi hermana».",
      "Ela é minha irmã", ["Ela e minha irma"],
      {"ela é meu irmã": "El posesivo concuerda con la cosa poseída: irmã es femenino, entonces minha.",
       "ela é minha irmão": "Irmã se escribe con ã final y el posesivo minha concuerda en femenino."},
      "Posesivo concuerda con el sustantivo: minha irmã (femenino).")
_item("portugues", "i1", "intermedio",
      "Completá en pretérito perfeito (verbo ir, yo): «Ontem eu ___ ao cinema».",
      "fui", [],
      {"ia": "Ia es imperfecto (acción habitual o en curso). Para ayer, hecho puntual, se usa fui."},
      "Pretérito perfeito de ir en primera persona: fui.")
_item("portugues", "i2", "intermedio",
      "Traducí al portugués: «Me gusta mucho la playa».",
      "Eu gosto muito da praia", ["Gosto muito da praia"],
      {"eu gosto muito a praia": "Gostar es gostar de; con artículo femenino praia se contrae en da.",
       "eu gosto muito de a praia": "La contracción de de + a es da."},
      "Gostar de + artículo: de + a = da.")
_item("portugues", "a1", "avanzado",
      "Traducí al portugués: «Si tuviera tiempo, viajaría».",
      "Se eu tivesse tempo viajaria", ["Se tiver tempo viajaria"],
      {"se eu teria tempo": "Tras se hipotético va el imperfecto de subjuntivo tivesse, no el condicional teria.",
       "se eu tinha tempo": "El condicional 2 pide subjuntivo: se eu tivesse."},
      "Condicional tipo 2: se + imperfecto de subjuntivo (tivesse), condicional (viajaria).")
_item("portugues", "a2", "avanzado",
      "Traducí al portugués: «Aunque llueva, voy».",
      "Mesmo que chova eu vou", ["Ainda que chova eu vou", "Mesmo que chova vou"],
      {"mesmo que chove": "Tras mesmo que se usa subjuntivo: chova.",
       "ainda que chove": "Tras ainda que se usa subjuntivo: chova."},
      "Concesión con mesmo que / ainda que + presente de subjuntivo (chova).")
_item("frances", "p1", "principiante",
      "Traducí al francés: «Yo tengo un hermano».",
      "J'ai un frère", [],
      {"je ai un frère": "Je + ai se contrae obligatoriamente en j'ai.",
       "j'ai un frere": "Frère lleva acento grave: frère."},
      "Elisión: je + voyelle → j'ai.")
_item("frances", "p2", "principiante",
      "Traducí al francés: «Ella es profesora».",
      "Elle est professeure", ["Elle est professeur"],
      {"elle est une professeure": "Tras el verbo être, las profesiones van sin artículo: elle est professeur(e)."},
      "Las profesiones con être no llevan artículo.")
_item("frances", "i1", "intermedio",
      "Completá en passé composé (verbo aller, yo): «Hier, je ___ au cinéma».",
      "suis allé", ["suis allée"],
      {"ai allé": "Aller forma el passé composé con être: je suis allé."},
      "Verbos de movimiento usan être en passé composé; participio concuerda: allé(e).")
_item("frances", "i2", "intermedio",
      "Traducí al francés: «Me gusta el chocolate».",
      "J'aime le chocolat", [],
      {"je aime le chocolat": "Je + aime se contrae en j'aime.",
       "j'aime le chocolat beaucoup": "El orden habitual es j'aime beaucoup le chocolat."},
      "Elisión j'aime y orden: sujeto + verbo + beaucoup + objeto.")
_item("frances", "a1", "avanzado",
      "Traducí al francés: «Si tuviera tiempo, viajaría».",
      "Si j'avais le temps je voyagerais", ["Si j'avais le temps je voyagerai"],
      {"si j'aurais le temps": "Tras si hipotético nunca va conditionnel: si j'avais.",
       "si j'aurais le temps je voyagerais": "Tras si va l'imparfait: si j'avais le temps."},
      "Conditionnel présent tras si: si + imparfait, conditionnel.")
_item("frances", "a2", "avanzado",
      "Completá en subjonctif (verbo venir): «Il faut que tu ___ demain».",
      "viennes", [],
      {"viens": "Il faut que exige subjonctif: que tu viennes."},
      "Il faut que + subjonctif; venir → que tu viennes.")
_item("italiano", "p1", "principiante",
      "Traducí al italiano: «Yo tengo dos hermanos».",
      "Io ho due fratelli", ["Ho due fratelli"],
      {"io ha due fratelli": "Primera persona: io ho, no ha (que es para él/ella)."},
      "Avere: io ho, tu hai, lui/lei ha; fratello → fratelli en plural.")
_item("italiano", "p2", "principiante",
      "Traducí al italiano: «Ella es mi amiga».",
      "Lei è mia amica", ["Lei è la mia amica"],
      {"lei è mio amica": "El posesivo concuerda con el sustantivo: amica es femenino, mia."},
      "Posesivo concuerda en género: mia amica.")
_item("italiano", "i1", "intermedio",
      "Completá en passato prossimo: «Ieri ___ andato al cinema» (verbo essere, yo).",
      "sono", [],
      {"ho": "Andare usa essere en passato prossimo: sono andato."},
      "Andare se conjuga con essere: sono andato/a.")
_item("italiano", "i2", "intermedio",
      "Traducí al italiano: «Me gusta mucho la música».",
      "Mi piace molto la musica", [],
      {"mi piacciono molto la musica": "Piacere concuerda con el sujeto: la musica (singular) → mi piace."},
      "Piacere concuerda con lo que gusta: mi piace la musica / mi piacciono le canzoni.")
_item("italiano", "a1", "avanzado",
      "Completá en condizionale (verbo viaggiare): «Se avessi tempo, ___ in Italia».",
      "viaggerei", [],
      {"viaggio": "El periodo hipotético pide condizionale: viaggerei."},
      "Se + congiuntivo imperfetto, condizionale presente: viaggerei.")
_item("italiano", "a2", "avanzado",
      "Completá en congiuntivo (verbo avere): «Penso che lui ___ ragione».",
      "abbia", [],
      {"ha": "Penso che exige congiuntivo: che lui abbia."},
      "Verbos de opinión + che + congiuntivo: abbia.")
_item("catalan", "p1", "principiante",
      "Traducí al catalán: «Yo tengo un gato».",
      "Jo tinc un gat", ["Tinc un gat"],
      {"jo tinc un gato": "«Gato» en catalán es gat, sin o final."},
      "Tinc es la primera persona de tenir; gat se escribe sin -o.")
_item("catalan", "p2", "principiante",
      "Traducí al catalán: «Ella es mi hermana».",
      "Ella és la meva germana", ["És la meva germana"],
      {"ella és meva germana": "El posesivo lleva artículo: la meva germana.",
       "ella és mi germana": "En catalán el posesivo va con artículo: la meva."},
      "Posesivos con artículo: la meva germana.")
_item("catalan", "i1", "intermedio",
      "Completá en pretèrit perfet (verbo anar, yo): «Ahir ___ anat al cinema».",
      "vaig", [],
      {"và": "Passat simple và es otra forma; el pretèrit perfet perifrástico es vaig + infinitivo: vaig anar."},
      "Pretèrit perfet perifrástico: vaig anar.")
_item("catalan", "i2", "intermedio",
      "Traducí al catalán: «Me gusta el pan».",
      "M'agrada el pa", [],
      {"em agrado el pa": "Agradar concuerda con el sujeto: el pa (singular) → m'agrada.",
       "m'agraden el pa": "El pa es singular: m'agrada."},
      "Agradar concuerda con lo que gusta: m'agrada el pa.")
_item("catalan", "a1", "avanzado",
      "Completá en condicional (verbo viatjar): «Si tingués temps, ___».",
      "viatjaria", [],
      {"viatjo": "El periodo condicional pide condicional: viatjaria."},
      "Si + imperfet de subjuntiu (tingués), condicional (viatjaria).")
_item("catalan", "a2", "avanzado",
      "Completá en subjuntivo (verbo venir): «Cal que tu ___ demà».",
      "vinguis", [],
      {"vens": "Cal que exige subjuntivo: que tu vinguis."},
      "Cal que + subjuntivo: vingui, vinguis, vingui…")
_item("gallego", "p1", "principiante",
      "Traducí al gallego: «Yo tengo un perro».",
      "Eu teño un can", ["Teño un can"],
      {"eu tenho um can": "El verbo gallego es ter (teño), no tenho; y el artículo indeterminado es un."},
      "Teño es la primera persona de ter; can = perro.")
_item("gallego", "p2", "principiante",
      "Traducí al gallego: «Ella es mi hermana».",
      "Ela é a miña irmá", ["É a miña irmá"],
      {"ela é miña irmá": "El posesivo va con artículo: a miña irmá."},
      "Posesivos con artículo: a miña irmá.")
_item("gallego", "i1", "intermedio",
      "Completá en pretérito (verbo ir, yo): «Ontem ___ ao cine».",
      "fun", [],
      {"fui": "Fui es castellano; el pretérito gallego de ir en primera persona es fun."},
      "Ir en pretérito: fun, fuches, foi…")
_item("gallego", "i2", "intermedio",
      "Traducí al gallego: «Me gusta mucho el pan».",
      "Gústame moito o pan", [],
      {"gosto moito o pan": "Gustar se construye como en español: gústame + sujeto."},
      "Gustar: gústame o pan; concuerda con el sujeto.")
_item("gallego", "a1", "avanzado",
      "Completá en condicional (verbo viaxar): «Se tivese tempo, ___».",
      "viaxaría", [],
      {"viaxo": "El periodo condicional pide condicional: viaxaría."},
      "Se + imperfecto de subjuntivo (tivese), condicional (viaxaría).")
_item("gallego", "a2", "avanzado",
      "Completá en subjuntivo (verbo vir): «É necesario que ___ mañá».",
      "veñas", [],
      {"veñes": "La construcción pide subjuntivo: que veñas."},
      "É necesario que + subjuntivo: veñas.")
_item("espanol", "p1", "principiante",
      "Completá con ser o estar: «Yo ___ argentino».",
      "soy", [],
      {"estoy": "La nacionalidad se expresa con ser: yo soy argentino."},
      "Ser para identidad y origen; estar para estados y ubicación.")
_item("espanol", "p2", "principiante",
      "Completá con haber: «___ dos libros en la mesa».",
      "hay", [],
      {"están": "Para existencia se usa hay; están describe ubicación de algo ya conocido."},
      "Hay expresa existencia; está/están, ubicación de algo identificado.")
_item("espanol", "i1", "intermedio",
      "Completá en pretérito indefinido (verbo ir, yo): «Ayer ___ al cine».",
      "fui", [],
      {"iba": "Iba es imperfecto; para un hecho puntual de ayer se usa fui."},
      "Indefinido de ir: fui, fuiste, fue…")
_item("espanol", "i2", "intermedio",
      "Completá con el artículo: «Me gusta mucho ___ playa».",
      "la", [],
      {"el": "Playa es femenino: la playa."},
      "Artículo definido femenino singular: la.")
_item("espanol", "a1", "avanzado",
      "Completá en imperfecto de subjuntivo (verbo tener): «Si ___ tiempo, viajaría».",
      "tuviera", ["tuviese"],
      {"tendría": "Tras si hipotético no va condicional: si tuviera/tuviese."},
      "Si + imperfecto de subjuntivo (tuviera/tuviese), condicional (viajaría).")
_item("espanol", "a2", "avanzado",
      "Completá en presente de subjuntivo (verbo venir): «Espero que ___ mañana».",
      "vengas", [],
      {"vienes": "Espero que pide subjuntivo: vengas."},
      "Espero que + subjuntivo: vengas.")
_item("rumano", "p1", "principiante",
      "Traducí al rumano: «Yo tengo un hermano».",
      "Eu am un frate", ["Am un frate"],
      {"eu sunt un frate": "La posesión se expresa con a avea: eu am un frate, no con a fi (sunt)."},
      "A avea: eu am, tu ai, el/ea are; frate = hermano.")
_item("rumano", "p2", "principiante",
      "Traducí al rumano: «Ella es mi hermana».",
      "Ea este sora mea", [],
      {"ea este mea sora": "El posesivo va después del sustantivo: sora mea."},
      "Posesivo pospuesto: sora mea (hermana mía).")
_item("rumano", "i1", "intermedio",
      "Completá en perfect compus (verbo a merge, yo): «Ieri ___ la cinema».",
      "am mers", [],
      {"am merge": "El participio de a merge es mers: am mers."},
      "Perfect compus: am + participio (mers).")
_item("rumano", "i2", "intermedio",
      "Traducí al rumano: «Me gusta el café».",
      "Îmi place cafeaua", [],
      {"îmi plac cafeaua": "Cafeaua es singular: îmi place."},
      "A plăcea concuerda con el sujeto: îmi place cafeaua.")
_item("rumano", "a1", "avanzado",
      "Completá en condicional (verbo a călători): «Dacă aș avea timp, ___».",
      "aș călători", [],
      {"călătoresc": "El periodo condicional pide condicional: aș călători."},
      "Dacă + condicional (aș avea), condicional (aș călători).")
_item("rumano", "a2", "avanzado",
      "Completá en conjunctiv (verbo a veni): «Vreau ca tu ___ mâine».",
      "să vii", [],
      {"să veni": "El conjunctivo de a veni en segunda persona es să vii."},
      "Vreau ca + subiect + conjunctiv: să vii.")
_item("guarani", "p1", "principiante",
      "Traducí al guaraní: «Gracias».",
      "Aguyje", [],
      {},
      "Aguyje es la forma cotidiana de agradecer.")
_item("guarani", "p2", "principiante",
      "¿Cuál es el saludo general en guaraní? (una palabra)",
      "Mba'éichapa", ["Mba'eichapa"],
      {"mbaeichapa": "El puso (') separa mba y e: mba'éichapa."},
      "Mba'éichapa sirve para saludar y preguntar cómo está alguien.")
_item("guarani", "p3", "principiante",
      "Traducí al guaraní: «dos».",
      "mokõi", [],
      {"mokoi": "La o nasal se escribe õ: mokõi."},
      "Las vocales nasales no son adorno: mokõi lleva õ.")
_item("guarani", "p4", "principiante",
      "Traducí al guaraní: «agua».",
      "y", [],
      {"agua": "«Agua» en guaraní es y."},
      "Y es agua; en guaraní la y es vocal central, no consonante.")
_item("guarani", "i1", "intermedio",
      "Conjugá «guata» (caminar) en primera persona del singular: «Yo camino».",
      "aguata", ["a-guata"],
      {"che guata": "La persona va en el prefijo verbal: a-guata; «che guata» es calco del español."},
      "Verbos activos: a- (yo), re- (vos), o- (él/ella).")
_item("guarani", "i2", "intermedio",
      "Negá la frase «Aikuaa» (lo sé).",
      "ndaikuaái", ["Ndaikuaai"],
      {"no aikuaa": "La negación usa el circunfijo nda-…-i, no la palabra no."},
      "Negación oral: nda-…-i. Ndaikuaái = no lo sé.")
_item("guarani", "i3", "intermedio",
      "Traducí: «No hay».",
      "ndaipóri", ["Ndaipori"],
      {"no hay": "En guaraní se dice ndaipóri, con negación n-…-i."},
      "Ndaipóri es una de las expresiones más frecuentes.")
_item("guarani", "i4", "intermedio",
      "Completá la posesión: «Che ___» (mi casa).",
      "róga", [],
      {"óga": "Óga es casa sin poseedor; con poseedor aparece r-: che róga."},
      "La forma poseída de óga es róga: che róga, nde róga, hóga.")
_item("guarani", "a1", "avanzado",
      "Conjugá «karu» (comer) en primera persona plural exclusiva (nosotros, sin el oyente).",
      "rokaru", [],
      {"jakaru": "Ja- es inclusivo (incluye al oyente); ro- es exclusivo."},
      "Exclusivo oral ro-; inclusivo oral ja-.")
_item("guarani", "a2", "avanzado",
      "Traducí con posesión de tercera persona: «su casa» (de él o ella).",
      "hóga", [],
      {"ióga": "Ante vocal inicial, la tercera persona usa h-: hóga."},
      "Tercera persona posesiva: i- ante consonante, h- ante vocal (óga → hóga).")
_item("guarani", "a3", "avanzado",
      "Traducí al guaraní: «niño / niña».",
      "mitã", [],
      {"mita": "La a nasal se escribe ã: mitã."},
      "Mitã lleva ã nasal; sin tilde cambia la palabra.")
_item("guarani", "a4", "avanzado",
      "Traducí al guaraní: «palabra / idioma».",
      "ñe'ẽ", ["ñe'e"],
      {"ñee": "Falta la tilde nasal en la segunda e: ñe'ẽ."},
      "Ñe'ẽ combina ñ, puso y e nasal final.")


def idiomas_disponibles():
    return list(IDIOMAS_CON_EJERCICIOS)


def _clave(idioma):
    clave = _normalizar(idioma)
    alias = {"espanol": "espanol", "castellano": "espanol", "portugues": "portugues",
             "frances": "frances", "italiano": "italiano", "catalan": "catalan",
             "gallego": "gallego", "ingles": "ingles", "rumano": "rumano",
             "guarani": "guarani"}
    return alias.get(clave)


def _normalizar_respuesta(clave, texto):
    return _normalizar_guarani(texto) if clave == "guarani" else _normalizar(texto)


def ejercicios(idioma, nivel="", cantidad=5):
    clave = _clave(idioma)
    if not clave or clave not in _ITEMS:
        return {"ok": False, "error": "Todavía no hay ejercicios preparados para %s." % (idioma or "ese idioma")}
    nivel = _normalizar(nivel)
    lista = [x for x in _ITEMS[clave] if not nivel or x["nivel"] == nivel]
    if not lista:
        return {"ok": False, "error": "No hay ejercicios de nivel %s para %s." % (nivel, idioma)}
    cantidad = max(1, min(int(cantidad or 5), len(lista)))
    elegidos = random.sample(lista, cantidad)
    publicos = [
        {"id": x["id"], "nivel": x["nivel"], "enunciado": x["enunciado"]}
        for x in elegidos
    ]
    return {"ok": True, "idioma": idioma, "total": len(lista), "ejercicios": publicos}


def corregir(idioma, ejercicio_id, respuesta):
    clave = _clave(idioma)
    if not clave:
        return {"ok": False, "error": "Idioma desconocido."}
    for item in _ITEMS.get(clave, []):
        if item["id"] != ejercicio_id:
            continue
        escrita = _normalizar_respuesta(clave, respuesta)
        if not escrita:
            return {"ok": False, "error": "Escribí una respuesta."}
        validas = {_normalizar_respuesta(clave, item["respuesta"])} | {
            _normalizar_respuesta(clave, a) for a in item["alternativas"]
        }
        if escrita in validas:
            return {"ok": True, "correcto": True, "correcta": item["respuesta"],
                    "explicacion": item["explicacion"]}
        for erronea, mensaje in item["errores"].items():
            if escrita == _normalizar_respuesta(clave, erronea):
                return {"ok": True, "correcto": False, "correcta": item["respuesta"],
                        "explicacion": mensaje, "error_tipico": True}
        return {"ok": True, "correcto": False, "correcta": item["respuesta"],
                "explicacion": "La forma correcta es «%s». %s" % (item["respuesta"], item["explicacion"])}
    return {"ok": False, "error": "Ejercicio desconocido."}
