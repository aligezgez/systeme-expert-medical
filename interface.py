import tkinter as tk
from tkinter import ttk, scrolledtext
import unicodedata
import difflib
from pyswip import Prolog

# ---------- Connexion Prolog ----------
prolog = Prolog()
prolog.consult("systeme_medical.pl")

# Noms affiches (nom Prolog -> texte)
NOMS = {
    "fievre": "Fièvre", "fatigue": "Fatigue", "toux": "Toux",
    "mal_de_tete": "Mal de tête", "douleurs_musculaires": "Douleurs musculaires",
    "frissons": "Frissons", "nez_qui_coule": "Nez qui coule",
    "nez_bouche": "Nez bouché", "eternuements": "Éternuements",
    "mal_de_gorge": "Mal de gorge", "nausees": "Nausées",
    "vomissements": "Vomissements", "diarrhee": "Diarrhée",
    "douleur_abdominale": "Douleur abdominale",
    "brulure_urinaire": "Brûlure urinaire",
    "envie_frequente_uriner": "Envie fréquente d'uriner",
    "douleur_bas_ventre": "Douleur bas ventre",
    "yeux_qui_grattent": "Yeux qui grattent",
    "douleur_thoracique": "Douleur thoracique", "confusion": "Confusion",
    "perte_connaissance": "Perte de connaissance",
    "difficulte_respiratoire_severe": "Difficulté respiratoire sévère",
    "toux_seche": "Toux sèche", "toux_grasse": "Toux grasse",
    "difficulte_respiratoire": "Difficulté respiratoire",
    "sensibilite_lumiere": "Sensibilité à la lumière",
    "douleur_pulsatile": "Douleur pulsatile", "vertiges": "Vertiges",
    "yeux_larmoyants": "Yeux larmoyants", "douleur_visage": "Douleur du visage",
    "perte_odorat": "Perte d'odorat"
}

# Categories du panneau
CATEGORIES = {
    "Généraux": ["fievre", "fatigue", "mal_de_tete",
                 "douleurs_musculaires", "frissons"],
    "Respiratoires": ["toux", "toux_seche", "toux_grasse", "nez_qui_coule",
                      "nez_bouche", "eternuements", "mal_de_gorge",
                      "difficulte_respiratoire"],
    "Digestifs": ["nausees", "vomissements", "diarrhee",
                  "douleur_abdominale"],
    "Neurologiques": ["sensibilite_lumiere", "douleur_pulsatile", "vertiges"],
    "Urinaires": ["brulure_urinaire", "envie_frequente_uriner",
                  "douleur_bas_ventre"],
    "ORL et allergiques": ["yeux_qui_grattent", "yeux_larmoyants",
                           "douleur_visage", "perte_odorat"],
    "Signes d'alerte": ["douleur_thoracique", "confusion",
                        "perte_connaissance",
                        "difficulte_respiratoire_severe"]
}

DESCRIPTIONS = {
    "grippe": "Infection virale pouvant provoquer de la fièvre et de la fatigue.",
    "rhume": "Infection virale des voies respiratoires supérieures.",
    "gastro_enterite": "Inflammation du système digestif.",
    "migraine": "Trouble neurologique pouvant provoquer des maux de tête intenses.",
    "angine": "Inflammation de la gorge et des amygdales.",
    "infection_urinaire": "Infection touchant une partie du système urinaire.",
    "allergie_respiratoire": "Réaction allergique affectant les voies respiratoires.",
    "sinusite": "Inflammation des sinus.",
    "bronchite": "Inflammation des bronches.",
    "pneumonie": "Infection touchant les poumons."
}

# ---------- Chargement des regles depuis Prolog ----------
REGLES = {}
for r in list(prolog.query("regle(Id, Maladie, Symptomes)")):
    REGLES[int(r["Id"])] = (str(r["Maladie"]), [str(s) for s in r["Symptomes"]])

ALERTES = [str(r["S"]) for r in list(prolog.query("signe_alerte(S)"))]

# Pour chaque maladie : numeros de ses regles et tous ses symptomes
MALADIES = {}
for num, (maladie, symptomes) in REGLES.items():
    ids, tous = MALADIES.setdefault(maladie, ([], []))
    ids.append(num)
    for s in symptomes:
        if s not in tous:
            tous.append(s)

# ---------- Etat de la conversation ----------
OUI = ("oui", "o", "yes", "y")
NON = ("non", "n", "no")

oui = set()           # symptomes confirmes
non = set()           # symptomes refuses
question = None       # symptome en cours de question
attente = "symptome"  # "symptome", "reponse" ou "fin"
deja_affiche = set()  # maladies deja annoncees
suggestions = []      # symptomes proposes apres une faute de frappe
avant = "symptome"    # etat avant la confirmation

def normaliser(texte):
    texte = unicodedata.normalize("NFD", texte.lower())
    texte = "".join(c for c in texte if unicodedata.category(c) != "Mn")
    return texte.strip()


# nom normalise -> nom prolog
INDEX = {normaliser(nom): code for code, nom in NOMS.items()}


def chercher_exact(texte):
    # Nom exact, ou phrase contenant un nom complet de symptome
    t = normaliser(texte)
    if t in INDEX:
        return INDEX[t]
    for nom in sorted(INDEX, key=len, reverse=True):
        if nom in t:
            return INDEX[nom]
    return None


def chercher_suggestions(texte):
    # Jusqu'a 3 symptomes proches (debut du mot, puis ressemblance)
    t = normaliser(texte)
    resultat = []
    if len(t) >= 2:
        resultat += [c for n, c in INDEX.items() if n.startswith(t)]
    for p in difflib.get_close_matches(t, list(INDEX), n=3, cutoff=0.6):
        if INDEX[p] not in resultat:
            resultat.append(INDEX[p])
    return resultat[:3]


# ---------- Affichage du chat ----------
def ecrire(auteur, texte, tag):
    zone.config(state="normal")
    zone.insert("end", f"{auteur} : {texte}\n\n", tag)
    zone.config(state="disabled")
    zone.see("end")


def systeme(texte, tag="bot"):
    ecrire("Système", texte, tag)


def medecin(texte):
    ecrire("Médecin", texte, "doc")


# ---------- Logique ----------
def prochaine_question():
    # Maladies encore possibles : aucun symptome refuse, au moins un confirme
    score = {}
    for maladie, (ids, tous) in MALADIES.items():
        if any(s in non for s in tous):
            continue
        nb_oui = sum(s in oui for s in tous)
        if nb_oui == 0:
            continue
        for s in tous:
            if s not in oui and s not in non:
                score[s] = score.get(s, 0) + nb_oui
    if not score:
        return None
    return max(score, key=score.get)


def annoncer_regles_completes():
    confirmees = {str(r["Maladie"]) for r in
                  list(prolog.query("maladie_confirmee(Maladie)"))}
    for maladie in confirmees:
        if maladie in deja_affiche:
            continue
        deja_affiche.add(maladie)
        ids, tous = MALADIES[maladie]
        nom = maladie.replace("_", " ").capitalize()
        raison = " + ".join(NOMS[s] for s in tous)
        regles_txt = ", ".join(str(i) for i in ids)
        systeme(
            f"Hypothèse possible : {nom}\n"
            f"Description : {DESCRIPTIONS[maladie]}\n"
            f"Raison (règles {regles_txt}) : {raison}",
            "resultat"
        )


def maladies_proches():
    # Maladies non confirmees avec au moins 50 % de symptomes confirmes
    proches = []
    for maladie, (ids, tous) in MALADIES.items():
        if maladie in deja_affiche:
            continue
        nb = sum(s in oui for s in tous)
        if nb == 0 or nb / len(tous) < 0.5:
            continue
        refuses = [NOMS[s].lower() for s in tous if s in non]
        proches.append((nb / len(tous), maladie, nb, len(tous), refuses))
    proches.sort(reverse=True)

    lignes = []
    for ratio, maladie, nb, total, refuses in proches[:3]:
        nom = maladie.replace("_", " ").capitalize()
        ligne = f"- {nom} : {nb}/{total} symptômes confirmés"
        if refuses:
            ligne += ", écartée car pas de " + ", ".join(refuses)
        lignes.append(ligne)
    return lignes


def afficher_fin():
    if deja_affiche:
        texte = "Fin de l'analyse."
    else:
        texte = "Fin de l'analyse : aucune maladie ne correspond."
    proches = maladies_proches()
    if proches:
        texte += "\n\nMaladies proches (écartées) :\n" + "\n".join(proches)
    texte += "\n\nCliquez sur « Nouveau patient » pour recommencer."
    systeme(texte)

def bloquer_chat():
    entree.config(state="disabled")
    bouton_envoyer.config(state="disabled")


def debloquer_chat():
    entree.config(state="normal")
    bouton_envoyer.config(state="normal")
    entree.focus()


def poser_suivante():
    global question, attente
    annoncer_regles_completes()
    question = prochaine_question()
    if question:
        attente = "reponse"
        systeme(f"Le patient a-t-il : {NOMS[question]} ? (oui / non)")
    else:
        attente = "fin"
        afficher_fin()
        bloquer_chat()


def confirmer(symptome):
    oui.add(symptome)
    prolog.assertz(f"symptome_patient({symptome})")
    if symptome in ALERTES:
        systeme("ATTENTION : signe d'alerte détecté ! "
                "Une évaluation médicale urgente est nécessaire.", "alerte")


def ajouter_nouveau(symptome):
    # Ajout d'un symptome (tape ou choisi dans le panneau)
    if symptome in oui:
        systeme(f"« {NOMS[symptome]} » est déjà noté.")
        return
    non.discard(symptome)
    confirmer(symptome)
    poser_suivante()


def proposer_suggestion():
    global attente
    if suggestions:
        attente = "confirmation"
        systeme(f"Vouliez-vous dire : {NOMS[suggestions[0]]} ? (oui / non)")
        return
    systeme("Je ne trouve pas ce symptôme. Utilisez la liste à droite.")
    attente = avant
    if avant == "reponse":
        systeme(f"Le patient a-t-il : {NOMS[question]} ? (oui / non)")

def envoyer(event=None):
    global avant
    if attente == "fin":
        return
    texte = entree.get().strip()
    if not texte:
        return
    entree.delete(0, "end")
    medecin(texte)
    t = normaliser(texte)

    if t == "nouveau":
        nouveau_patient()
        return

    # Confirmation d'une suggestion
    if attente == "confirmation":
        if t in OUI:
            symptome = suggestions[0]
            suggestions.clear()
            ajouter_nouveau(symptome)
        elif t in NON:
            suggestions.pop(0)
            proposer_suggestion()
        else:
            systeme("Répondez par « oui » ou « non ».")
        return

    # Reponse a une question
    if attente == "reponse":
        if t in OUI:
            confirmer(question)
            poser_suivante()
            return
        if t in NON:
            non.add(question)
            poser_suivante()
            return

    # Symptome tape par le medecin
    symptome = chercher_exact(texte)
    if symptome:
        ajouter_nouveau(symptome)
        return

    suggestions.clear()
    suggestions.extend(chercher_suggestions(texte))
    if suggestions:
        avant = attente
        proposer_suggestion()
    elif attente == "reponse":
        systeme("Répondez par « oui » ou « non ».")
    else:
        systeme("Je ne connais pas ce symptôme. "
                "Utilisez la liste à droite.")


def nouveau_patient():
    global question, attente
    debloquer_chat()
    list(prolog.query("reinitialiser_patient"))
    oui.clear()
    non.clear()
    deja_affiche.clear()
    suggestions.clear()
    question = None
    attente = "symptome"
    zone.config(state="normal")
    zone.delete("1.0", "end")
    zone.config(state="disabled")
    systeme("Bonjour docteur. Quel est le premier symptôme du patient ?")


# ---------- Panneau des symptomes ----------
def correspond(code, filtre):
    # Chaque mot tape doit etre le debut d'un mot du symptome
    mots = normaliser(NOMS[code]).replace("'", " ").split()
    return all(any(m.startswith(f) for m in mots) for f in filtre.split())


def remplir_arbre(filtre=""):
    arbre.delete(*arbre.get_children())
    f = normaliser(filtre)
    for categorie, codes in CATEGORIES.items():
        visibles = [c for c in codes if correspond(c, f)]
        if not visibles:
            continue
        parent = arbre.insert("", "end", text=categorie, open=True)
        for c in visibles:
            arbre.insert(parent, "end", iid=c, text=NOMS[c])


def double_clic(event):
    if attente == "fin":
        return
    item = arbre.identify_row(event.y)
    if item in NOMS:
        medecin(NOMS[item])
        ajouter_nouveau(item)


# ---------- Interface Tkinter ----------
fenetre = tk.Tk()
fenetre.title("Système Expert Médical - Chat")
fenetre.geometry("1100x700")
fenetre.configure(bg="#f0f2f5")

titre = tk.Label(fenetre, text="SYSTÈME EXPERT MÉDICAL",
                 font=("Arial", 20, "bold"), bg="#f0f2f5", fg="#1f2937")
titre.pack(pady=10)

avertissement = tk.Label(
    fenetre,
    text="Projet pédagogique : ces résultats sont des hypothèses, pas un diagnostic médical.",
    font=("Arial", 10, "italic"), bg="#f0f2f5", fg="#b91c1c")
avertissement.pack(side="bottom", pady=5)

corps = tk.Frame(fenetre, bg="#f0f2f5")
corps.pack(fill="both", expand=True, padx=20)

# Partie gauche : chat
gauche = tk.Frame(corps, bg="#f0f2f5")
gauche.pack(side="left", fill="both", expand=True)

zone = scrolledtext.ScrolledText(gauche, wrap="word", font=("Arial", 12),
                                 state="disabled", bg="white", height=22)
zone.pack(fill="both", expand=True, pady=5)
zone.tag_config("bot", foreground="#1f2937")
zone.tag_config("doc", foreground="#2563eb")
zone.tag_config("resultat", foreground="#047857", font=("Arial", 12, "bold"))
zone.tag_config("alerte", foreground="#b91c1c", font=("Arial", 12, "bold"))

bas = tk.Frame(gauche, bg="#f0f2f5")
bas.pack(fill="x", pady=8)

entree = tk.Entry(bas, font=("Arial", 13))
entree.pack(side="left", fill="x", expand=True, ipady=6)
entree.bind("<Return>", envoyer)
entree.focus()

bouton_envoyer = tk.Button(bas, text="Envoyer", command=envoyer,
                           font=("Arial", 11, "bold"),
                           bg="#2563eb", fg="white", padx=15)
bouton_envoyer.pack(side="left", padx=5)
tk.Button(bas, text="Nouveau patient", command=nouveau_patient,
          font=("Arial", 11, "bold"), bg="#6b7280", fg="white",
          padx=15).pack(side="left")

# Partie droite : panneau des symptomes
droite = tk.Frame(corps, bg="#f0f2f5", width=280)
droite.pack(side="right", fill="y", padx=(15, 0), pady=5)

tk.Label(droite, text="Liste des symptômes", font=("Arial", 12, "bold"),
         bg="#f0f2f5", fg="#1f2937").pack(anchor="w")
tk.Label(droite, text="Double-clic pour ajouter", font=("Arial", 9, "italic"),
         bg="#f0f2f5", fg="#555555").pack(anchor="w")

recherche = tk.StringVar()
recherche.trace_add("write", lambda *args: remplir_arbre(recherche.get()))
tk.Entry(droite, textvariable=recherche, font=("Arial", 11)).pack(
    fill="x", pady=5, ipady=3)

cadre_arbre = tk.Frame(droite)
cadre_arbre.pack(fill="both", expand=True)

arbre = ttk.Treeview(cadre_arbre, show="tree", selectmode="browse")
barre = ttk.Scrollbar(cadre_arbre, orient="vertical", command=arbre.yview)
arbre.configure(yscrollcommand=barre.set)
arbre.column("#0", width=250)
arbre.pack(side="left", fill="both", expand=True)
barre.pack(side="right", fill="y")
arbre.bind("<Double-1>", double_clic)

remplir_arbre()
nouveau_patient()
fenetre.mainloop()