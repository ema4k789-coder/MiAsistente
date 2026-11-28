import unicodedata

FRASES = {
    "ingles": {
        "nombre": "inglés",
        "frases": [
            {"texto": "Good morning, how are you?", "traduccion": "Buenos días, ¿cómo estás?",
             "fonetica": "gud MÓR-ning, jáu ar iú"},
            {"texto": "I would like a coffee, please.", "traduccion": "Quisiera un café, por favor.",
             "fonetica": "ái uúd láik a cófi, pliis"},
            {"texto": "Where is the train station?", "traduccion": "¿Dónde está la estación de tren?",
             "fonetica": "uér is de tréin stéishon"},
            {"texto": "Can you help me, please?", "traduccion": "¿Me puedes ayudar, por favor?",
             "fonetica": "can iú jélp mi, pliis"},
            {"texto": "See you tomorrow.", "traduccion": "Nos vemos mañana.",
             "fonetica": "sí iú tumórou"},
        ],
    },
    "portugues": {
        "nombre": "portugués",
        "frases": [
            {"texto": "Bom dia, como você está?", "traduccion": "Buenos días, ¿cómo está?",
             "fonetica": "bon DÍA, cómu vosé está"},
            {"texto": "Eu gostaria de um café, por favor.", "traduccion": "Quisiera un café, por favor.",
             "fonetica": "eu gostaría de un cafÉ, pur favór"},
            {"texto": "Onde fica a estação de trem?", "traduccion": "¿Dónde está la estación de tren?",
             "fonetica": "ÓNDE fica a estassÁU de tren"},
            {"texto": "Você pode me ajudar?", "traduccion": "¿Puede ayudarme?",
             "fonetica": "vosé póde mi ajudár"},
            {"texto": "Até amanhã.", "traduccion": "Hasta mañana.",
             "fonetica": "atÉ amañán"},
        ],
    },
    "frances": {
        "nombre": "francés",
        "frases": [
            {"texto": "Bonjour, comment allez-vous ?", "traduccion": "Buenos días, ¿cómo está?",
             "fonetica": "bonshÚR, comán talÉ vú"},
            {"texto": "Je voudrais un café, s'il vous plaît.", "traduccion": "Quisiera un café, por favor.",
             "fonetica": "zhë vudRÉ un cafÉ, sil vú PLÉ"},
            {"texto": "Où est la gare ?", "traduccion": "¿Dónde está la estación?",
             "fonetica": "ú é la gár"},
            {"texto": "Pouvez-vous m'aider ?", "traduccion": "¿Puede ayudarme?",
             "fonetica": "puvÉ vú medÉ"},
            {"texto": "À demain.", "traduccion": "Hasta mañana.",
             "fonetica": "a demÁN"},
        ],
    },
    "italiano": {
        "nombre": "italiano",
        "frases": [
            {"texto": "Buongiorno, come sta?", "traduccion": "Buenos días, ¿cómo está?",
             "fonetica": "buonYÓRNO, cóme stá"},
            {"texto": "Vorrei un caffè, per favore.", "traduccion": "Quisiera un café, por favor.",
             "fonetica": "vorRéi un cafFÉ, per favóre"},
            {"texto": "Dov'è la stazione?", "traduccion": "¿Dónde está la estación?",
             "fonetica": "dovÉ la statsIÓne"},
            {"texto": "Puoi aiutarmi?", "traduccion": "¿Puedes ayudarme?",
             "fonetica": "puói aiutármi"},
            {"texto": "A domani.", "traduccion": "Hasta mañana.",
             "fonetica": "a domÁni"},
        ],
    },
    "guarani": {
        "nombre": "guaraní",
        "frases": [
            {"texto": "Mba'éichapa?", "traduccion": "Hola, ¿cómo estás?",
             "fonetica": "mba-ÉI-cha-pa (corte tras mba)"},
            {"texto": "Aguyje.", "traduccion": "Gracias.",
             "fonetica": "a-gu-YE (j inglesa)"},
            {"texto": "Che réra…", "traduccion": "Me llamo…",
             "fonetica": "she RÉ-ra"},
            {"texto": "Mba'éichapa nde réra?", "traduccion": "¿Cómo te llamás?",
             "fonetica": "mba-ÉI-cha-pa nde RÉ-ra"},
            {"texto": "Aiko porã, aguyje.", "traduccion": "Estoy bien, gracias.",
             "fonetica": "ai-KO po-RÃ, a-gu-YE"},
            {"texto": "Jajohecha peve.", "traduccion": "Hasta luego.",
             "fonetica": "ja-jo-É-cha PE-ve"},
            {"texto": "Ndaipóri.", "traduccion": "No hay.",
             "fonetica": "ndai-PÓ-ri"},
            {"texto": "Che akãrasy.", "traduccion": "Me duele la cabeza.",
             "fonetica": "she a-kã-ra-SY"},
            {"texto": "Rohayhu.", "traduccion": "Te quiero.",
             "fonetica": "ro-ha-YU"},
        ],
    },
}


def _clave(idioma):
    texto = unicodedata.normalize("NFD", (idioma or "").strip().lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return texto.replace(" ", "")


def frases(idioma):
    clave = _clave(idioma)
    datos = FRASES.get(clave)
    if not datos:
        return {"ok": False,
                "error": "Todavía no hay frases de pronunciación para %s." % (idioma or "ese idioma")}
    return {"ok": True, "idioma": datos["nombre"], "frases": list(datos["frases"])}
