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
attente = "symptome"  # "symptome", "reponse", "confirmation" ou "fin"
deja_affiche = set()  # maladies deja annoncees
suggestions = []      # symptomes proposes apres une faute de frappe
avant = "symptome"    # etat avant la confirmation

# ---------- Couleurs et polices ----------
BG = "#f1f5f9"
BLANC = "#ffffff"
SOMBRE = "#0f172a"
BLEU = "#2563eb"
BLEU_CLAIR = "#dbeafe"
GRIS = "#64748b"
GRIS_CLAIR = "#e2e8f0"
VERT = "#059669"
VERT_CLAIR = "#d1fae5"
ROUGE = "#dc2626"
ROUGE_CLAIR = "#fee2e2"

POLICE = "Segoe UI"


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
    if tag == "doc":
        zone.insert("end", "Médecin\n", "nom_doc")
    else:
        zone.insert("end", "Système\n", "nom_bot")
    zone.insert("end", f" {texte} \n", tag)
    zone.insert("end", "\n")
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
            f"✔ Hypothèse possible : {nom}\n"
            f"Description : {DESCRIPTIONS[maladie]}\n"
            f"Raison (règles {regles_txt}) : {raison}",
            "resultat"
        )


def maladies_proches():
    # Retient les 3 maladies non confirmees les plus proches,
    # sans symptome explicitement refuse et avec au moins 50 % de correspondance.
    proches = []
    for maladie, (ids, tous) in MALADIES.items():
        if maladie in deja_affiche or any(s in non for s in tous):
            continue
        nb = sum(s in oui for s in tous)
        ratio = nb / len(tous) if tous else 0
        if nb == 0 or ratio < 0.5:
            continue
        proches.append((ratio, maladie, nb, len(tous)))
    proches.sort(reverse=True)

    lignes = []
    for ratio, maladie, nb, total in proches[:3]:
        nom = maladie.replace("_", " ").capitalize()
        lignes.append(f"- {nom} : {nb}/{total} symptômes confirmés")
    return lignes


def afficher_fin():
    # Bilan final : maladies confirmées puis maladies proches non confirmées.
    texte = "L'analyse des symptômes est terminée."
    if deja_affiche:
        noms = [m.replace("_", " ").capitalize()
                for m in sorted(deja_affiche)]
        texte += "\n\nHypothèse(s) confirmée(s) :\n" + "\n".join(
            f"✔ {nom}" for nom in noms)
    else:
        texte += "\n\nAucune maladie n'a été confirmée."

    proches = maladies_proches()
    if proches:
        texte += "\n\nAutres hypothèses proches (non confirmées) :\n"
        texte += "\n".join(proches)
    else:
        texte += "\n\nAucune autre hypothèse proche n'a été retenue."

    texte += "\n\nCliquez sur « Nouveau patient » pour commencer une nouvelle analyse."
    systeme(texte)
    onglets.select(onglet_analyse)


def bloquer_chat():
    # À la fin : cacher Oui/Non et remplacer la saisie par Nouveau patient.
    rapide.pack_forget()
    saisie.pack_forget()
    bouton_nouveau.pack(fill="x", pady=(0, 2))


def debloquer_chat():
    # Au démarrage d'un nouveau patient, restaurer les contrôles habituels.
    bouton_nouveau.pack_forget()
    rapide.pack(fill="x", pady=(0, 8))
    saisie.pack(fill="x")
    entree.config(state="normal")
    bouton_envoyer.config(state="normal")
    entree.focus()


def poser_suivante():
    global question, attente
    annoncer_regles_completes()
    question = prochaine_question()
    if question:
        attente = "reponse"
        systeme(f"Le patient a-t-il : {NOMS[question]} ?")
    else:
        attente = "fin"
        afficher_fin()
        bloquer_chat()
    rafraichir()


def confirmer(symptome):
    oui.add(symptome)
    prolog.assertz(f"symptome_patient({symptome})")
    if symptome in ALERTES:
        systeme("ATTENTION : signe d'alerte détecté ! "
                "Une évaluation médicale urgente est nécessaire.", "alerte")
        lbl_banniere.config(
            text=f"⚠  Signe d'alerte : {NOMS[symptome]} — évaluation médicale urgente")
        banniere.pack(fill="x", before=zone, pady=(0, 6))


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
        systeme(f"Vouliez-vous dire : {NOMS[suggestions[0]]} ?")
        return
    systeme("Je ne trouve pas ce symptôme. Utilisez la liste à droite.")
    attente = avant
    if avant == "reponse":
        systeme(f"Le patient a-t-il : {NOMS[question]} ?")


def traiter():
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


def envoyer(event=None):
    traiter()
    maj_boutons()


def repondre(mot):
    # Boutons rapides Oui / Non
    if attente not in ("reponse", "confirmation"):
        return
    entree.delete(0, "end")
    entree.insert(0, mot)
    envoyer()


def maj_boutons():
    etat = "normal" if attente in ("reponse", "confirmation") else "disabled"
    btn_oui.config(state=etat)
    btn_non.config(state=etat)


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
    banniere.pack_forget()
    zone.config(state="normal")
    zone.delete("1.0", "end")
    zone.config(state="disabled")
    systeme("Bonjour docteur. Quel est le premier symptôme du patient ?")
    rafraichir()


# ---------- Panneau des symptomes ----------
def correspond(code, filtre):
    # Chaque mot tape doit etre le debut d'un mot du symptome
    mots = normaliser(NOMS[code]).replace("'", " ").split()
    return all(any(m.startswith(f) for m in mots) for f in filtre.split())


def libelle(code):
    if code in oui:
        return "✔ " + NOMS[code]
    if code in non:
        return "✘ " + NOMS[code]
    return NOMS[code]


def remplir_arbre(filtre=""):
    arbre.delete(*arbre.get_children())
    f = normaliser(filtre)
    for categorie, codes in CATEGORIES.items():
        visibles = [c for c in codes if correspond(c, f)]
        if not visibles:
            continue
        parent = arbre.insert("", "end", text=categorie, open=True,
                              tags=("categorie",))
        for c in visibles:
            arbre.insert(parent, "end", iid=c, text=libelle(c),
                         tags=(etat_symptome(c),))


def etat_symptome(code):
    if code in oui:
        return "oui"
    if code in non:
        return "non"
    return "neutre"


def double_clic(event):
    if attente == "fin":
        return
    item = arbre.identify_row(event.y)
    if item in NOMS:
        medecin(NOMS[item])
        ajouter_nouveau(item)
        maj_boutons()


# ---------- Panneau d'analyse en direct ----------
def rafraichir_analyse():
    for w in cadre_analyse.winfo_children():
        w.destroy()

    if oui:
        lbl_confirmes.config(
            text=", ".join(NOMS[s] for s in sorted(oui, key=lambda x: NOMS[x])),
            fg=SOMBRE)
    else:
        lbl_confirmes.config(text="Aucun pour le moment", fg=GRIS)

    lignes = []
    for maladie, (ids, tous) in MALADIES.items():
        nb = sum(s in oui for s in tous)
        ecartee = any(s in non for s in tous)
        lignes.append((not ecartee, nb / len(tous), maladie, nb, len(tous),
                       ecartee))
    lignes.sort(reverse=True)

    for _, ratio, maladie, nb, total, ecartee in lignes:
        proche = (not ecartee and nb > 0 and ratio >= 0.5
                  and maladie not in deja_affiche)
        if maladie in deja_affiche:
            style, couleur, marque = "Vert.Horizontal.TProgressbar", VERT, "✔ "
            statut_maladie = "  (confirmée)"
        elif ecartee:
            style, couleur, marque = "Gris.Horizontal.TProgressbar", GRIS, ""
            statut_maladie = "  (écartée)"
        else:
            style, couleur, marque = "Bleu.Horizontal.TProgressbar", SOMBRE, ""
            statut_maladie = "  (proche)" if proche else ""
        nom = marque + maladie.replace("_", " ").capitalize() + statut_maladie

        ligne = tk.Frame(cadre_analyse, bg=BLANC)
        ligne.pack(fill="x", pady=4)
        haut = tk.Frame(ligne, bg=BLANC)
        haut.pack(fill="x")
        tk.Label(haut, text=nom, anchor="w", bg=BLANC, fg=couleur,
                 font=(POLICE, 10, "bold" if maladie in deja_affiche else "normal")
                 ).pack(side="left")
        tk.Label(haut, text=f"{nb}/{total}", bg=BLANC, fg=GRIS,
                 font=(POLICE, 9)).pack(side="right")
        ttk.Progressbar(ligne, style=style, maximum=100,
                        value=ratio * 100).pack(fill="x")


def rafraichir():
    # Met a jour le panneau d'analyse, l'arbre et la barre d'etat
    rafraichir_analyse()
    for code in NOMS:
        if arbre.exists(code):
            arbre.item(code, text=libelle(code), tags=(etat_symptome(code),))
    statut.config(text=f"{len(oui)} symptôme(s) confirmé(s)  •  "
                       f"{len(non)} écarté(s)  •  "
                       f"{len(deja_affiche)} hypothèse(s)")
    maj_boutons()


# ---------- Interface Tkinter ----------
fenetre = tk.Tk()
fenetre.title("Système Expert Médical")
fenetre.geometry("1180x740")
fenetre.minsize(980, 620)
fenetre.configure(bg=BG)

# Styles ttk
style = ttk.Style()
style.theme_use("clam")
for nom_style, couleur in (("Bleu", BLEU), ("Vert", VERT), ("Gris", "#94a3b8")):
    style.configure(f"{nom_style}.Horizontal.TProgressbar",
                    troughcolor=GRIS_CLAIR, background=couleur,
                    bordercolor=GRIS_CLAIR, lightcolor=couleur,
                    darkcolor=couleur, thickness=10)
style.configure("Treeview", font=(POLICE, 11), rowheight=28,
                background=BLANC, fieldbackground=BLANC, borderwidth=0)
style.map("Treeview", background=[("selected", BLEU_CLAIR)],
          foreground=[("selected", SOMBRE)])
style.configure("TNotebook", background=BG, borderwidth=0)
style.configure("TNotebook.Tab", font=(POLICE, 10, "bold"), padding=(14, 6))

# En-tete
entete = tk.Frame(fenetre, bg=SOMBRE)
entete.pack(fill="x")
tk.Label(entete, text="⚕  Système Expert Médical", bg=SOMBRE, fg="white",
         font=(POLICE, 17, "bold")).pack(side="left", padx=20, pady=12)

# Pied de page
pied = tk.Frame(fenetre, bg=BG)
pied.pack(side="bottom", fill="x", pady=(0, 6))
statut = tk.Label(pied, text="", bg=BG, fg=GRIS, font=(POLICE, 9))
statut.pack(side="left", padx=20)
tk.Label(pied,
         text="Projet pédagogique : ces résultats sont des hypothèses, "
              "pas un diagnostic médical.",
         font=(POLICE, 9, "italic"), bg=BG, fg=ROUGE).pack(side="right", padx=20)

corps = tk.Frame(fenetre, bg=BG)
corps.pack(fill="both", expand=True, padx=20, pady=12)

# Partie gauche : chat
gauche = tk.Frame(corps, bg=BG)
gauche.pack(side="left", fill="both", expand=True)

zone = scrolledtext.ScrolledText(gauche, wrap="word", font=(POLICE, 12),
                                 state="disabled", bg=BLANC, bd=0,
                                 highlightthickness=1,
                                 highlightbackground=GRIS_CLAIR,
                                 padx=10, pady=10, height=22)
zone.pack(fill="both", expand=True)
zone.tag_config("nom_bot", foreground=GRIS, font=(POLICE, 9, "bold"),
                lmargin1=14, lmargin2=14)
zone.tag_config("nom_doc", foreground=GRIS, font=(POLICE, 9, "bold"),
                justify="right", rmargin=14)
zone.tag_config("bot", background=GRIS_CLAIR, foreground=SOMBRE,
                lmargin1=14, lmargin2=14, rmargin=90,
                spacing1=6, spacing3=6)
zone.tag_config("doc", background=BLEU, foreground="white",
                justify="right", lmargin1=90, lmargin2=90, rmargin=14,
                spacing1=6, spacing3=6)
zone.tag_config("resultat", background=VERT_CLAIR, foreground="#065f46",
                font=(POLICE, 12, "bold"), lmargin1=14, lmargin2=14,
                rmargin=40, spacing1=6, spacing3=6)
zone.tag_config("alerte", background=ROUGE_CLAIR, foreground="#991b1b",
                font=(POLICE, 12, "bold"), lmargin1=14, lmargin2=14,
                rmargin=40, spacing1=6, spacing3=6)

# Banniere d'alerte (cachee par defaut)
banniere = tk.Frame(gauche, bg=ROUGE)
lbl_banniere = tk.Label(banniere, text="", bg=ROUGE, fg="white",
                        font=(POLICE, 11, "bold"), pady=8)
lbl_banniere.pack(fill="x")

# Zone de saisie
bas = tk.Frame(gauche, bg=BG)
bas.pack(fill="x", pady=(10, 0))

rapide = tk.Frame(bas, bg=BG)
rapide.pack(fill="x", pady=(0, 8))
btn_oui = tk.Button(rapide, text="✔  Oui", command=lambda: repondre("oui"),
                    font=(POLICE, 10, "bold"), bg=VERT, fg="white", bd=0,
                    activebackground="#047857", activeforeground="white",
                    disabledforeground="#cbd5e1", cursor="hand2",
                    padx=22, pady=5, state="disabled")
btn_oui.pack(side="left", padx=(0, 8))
btn_non = tk.Button(rapide, text="✘  Non", command=lambda: repondre("non"),
                    font=(POLICE, 10, "bold"), bg=ROUGE, fg="white", bd=0,
                    activebackground="#b91c1c", activeforeground="white",
                    disabledforeground="#cbd5e1", cursor="hand2",
                    padx=22, pady=5, state="disabled")
btn_non.pack(side="left")

saisie = tk.Frame(bas, bg=BG)
saisie.pack(fill="x")
entree = tk.Entry(saisie, font=(POLICE, 13), bd=0, highlightthickness=1,
                  highlightbackground=GRIS_CLAIR, highlightcolor=BLEU)
entree.pack(side="left", fill="x", expand=True, ipady=9)
entree.bind("<Return>", envoyer)
entree.focus()

bouton_envoyer = tk.Button(saisie, text="Envoyer  ➤", command=envoyer,
                           font=(POLICE, 11, "bold"), bg=BLEU, fg="white",
                           bd=0, activebackground="#1d4ed8",
                           activeforeground="white", cursor="hand2",
                           padx=18, pady=8)
bouton_envoyer.pack(side="left", padx=(8, 0))

# Ce bouton prend exactement la place du champ + Envoyer à la fin.
bouton_nouveau = tk.Button(
    bas, text="＋ Nouveau patient", command=nouveau_patient,
    font=(POLICE, 11, "bold"), bg=BLEU, fg="white", bd=0,
    activebackground="#1d4ed8", activeforeground="white",
    cursor="hand2", padx=18, pady=9
)

# Partie droite : onglets
droite = tk.Frame(corps, bg=BG, width=330)
droite.pack(side="right", fill="y", padx=(16, 0))
droite.pack_propagate(False)

onglets = ttk.Notebook(droite)
onglets.pack(fill="both", expand=True)

# Onglet 1 : liste des symptomes
onglet_symp = tk.Frame(onglets, bg=BLANC, padx=10, pady=10)
onglets.add(onglet_symp, text="Symptômes")

tk.Label(onglet_symp, text="Double-clic pour ajouter un symptôme",
         font=(POLICE, 9, "italic"), bg=BLANC, fg=GRIS).pack(anchor="w")

recherche = tk.StringVar()
recherche.trace_add("write", lambda *args: remplir_arbre(recherche.get()))
tk.Entry(onglet_symp, textvariable=recherche, font=(POLICE, 11), bd=0,
         highlightthickness=1, highlightbackground=GRIS_CLAIR,
         highlightcolor=BLEU).pack(fill="x", pady=8, ipady=5)

cadre_arbre = tk.Frame(onglet_symp, bg=BLANC)
cadre_arbre.pack(fill="both", expand=True)

arbre = ttk.Treeview(cadre_arbre, show="tree", selectmode="browse")
barre = ttk.Scrollbar(cadre_arbre, orient="vertical", command=arbre.yview)
arbre.configure(yscrollcommand=barre.set)
arbre.column("#0", width=270)
arbre.tag_configure("categorie", font=(POLICE, 10, "bold"), foreground=GRIS)
arbre.tag_configure("oui", foreground=VERT, font=(POLICE, 11, "bold"))
arbre.tag_configure("non", foreground=ROUGE)
arbre.tag_configure("neutre", foreground=SOMBRE)
arbre.pack(side="left", fill="both", expand=True)
barre.pack(side="right", fill="y")
arbre.bind("<Double-1>", double_clic)

# Onglet 2 : analyse en direct
onglet_analyse = tk.Frame(onglets, bg=BLANC, padx=12, pady=10)
onglets.add(onglet_analyse, text="Analyse en direct")

tk.Label(onglet_analyse, text="Symptômes confirmés", font=(POLICE, 10, "bold"),
         bg=BLANC, fg=SOMBRE).pack(anchor="w")
lbl_confirmes = tk.Label(onglet_analyse, text="", bg=BLANC, fg=GRIS,
                         font=(POLICE, 10), wraplength=280, justify="left",
                         anchor="w")
lbl_confirmes.pack(fill="x", pady=(2, 12))

tk.Label(onglet_analyse, text="Maladies possibles", font=(POLICE, 10, "bold"),
         bg=BLANC, fg=SOMBRE).pack(anchor="w")
cadre_analyse = tk.Frame(onglet_analyse, bg=BLANC)
cadre_analyse.pack(fill="both", expand=True, pady=(4, 0))

remplir_arbre()
# Au démarrage, afficher l'onglet Symptômes.
onglets.select(onglet_symp)
nouveau_patient()
fenetre.mainloop()
