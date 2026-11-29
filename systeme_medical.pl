% ==========================================
% SYSTEME EXPERT MEDICAL (version chat)
% ==========================================

% Liste des symptomes connus
symptome(fievre).
symptome(fatigue).
symptome(mal_de_tete).
symptome(douleurs_musculaires).
symptome(frissons).
symptome(toux).
symptome(toux_seche).
symptome(toux_grasse).
symptome(nez_qui_coule).
symptome(nez_bouche).
symptome(eternuements).
symptome(mal_de_gorge).
symptome(difficulte_respiratoire).
symptome(nausees).
symptome(vomissements).
symptome(diarrhee).
symptome(douleur_abdominale).
symptome(sensibilite_lumiere).
symptome(douleur_pulsatile).
symptome(vertiges).
symptome(brulure_urinaire).
symptome(envie_frequente_uriner).
symptome(douleur_bas_ventre).
symptome(yeux_qui_grattent).
symptome(yeux_larmoyants).
symptome(douleur_visage).
symptome(perte_odorat).
symptome(douleur_thoracique).
symptome(confusion).
symptome(perte_connaissance).
symptome(difficulte_respiratoire_severe).

% Signes d'alerte
signe_alerte(douleur_thoracique).
signe_alerte(confusion).
signe_alerte(perte_connaissance).
signe_alerte(difficulte_respiratoire_severe).

% Base de faits du patient
:- dynamic symptome_patient/1.

ajouter_symptome(S) :- assertz(symptome_patient(S)).
reinitialiser_patient :- retractall(symptome_patient(_)).

% ==========================================
% BASE DE REGLES : regle(Numero, Maladie, Symptomes)
% ==========================================

% Grippe
regle(1, grippe, [fievre, toux, douleurs_musculaires]).
regle(2, grippe, [fievre, frissons, fatigue]).
regle(3, grippe, [fievre, mal_de_tete, douleurs_musculaires]).

% Rhume
regle(4, rhume, [nez_qui_coule, eternuements, nez_bouche]).
regle(5, rhume, [mal_de_gorge, nez_qui_coule, eternuements]).
regle(6, rhume, [toux, nez_bouche, fatigue]).

% Gastro-enterite
regle(7, gastro_enterite, [diarrhee, vomissements, douleur_abdominale]).
regle(8, gastro_enterite, [nausees, diarrhee, douleur_abdominale]).
regle(9, gastro_enterite, [vomissements, fievre, nausees]).

% Migraine
regle(10, migraine, [mal_de_tete, douleur_pulsatile, sensibilite_lumiere]).
regle(11, migraine, [mal_de_tete, nausees, sensibilite_lumiere]).
regle(12, migraine, [douleur_pulsatile, vertiges, mal_de_tete]).
regle(13, migraine, [mal_de_tete, nausees, fatigue]).

% Angine
regle(14, angine, [mal_de_gorge, fievre, mal_de_tete]).
regle(15, angine, [mal_de_gorge, fievre, fatigue]).
regle(16, angine, [mal_de_gorge, frissons, fievre]).

% Infection urinaire
regle(17, infection_urinaire, [brulure_urinaire, envie_frequente_uriner, douleur_bas_ventre]).
regle(18, infection_urinaire, [brulure_urinaire, envie_frequente_uriner, fievre]).
regle(19, infection_urinaire, [brulure_urinaire, douleur_bas_ventre, fievre]).

% Allergie respiratoire
regle(20, allergie_respiratoire, [eternuements, yeux_qui_grattent, nez_qui_coule]).
regle(21, allergie_respiratoire, [yeux_larmoyants, yeux_qui_grattent, eternuements]).
regle(22, allergie_respiratoire, [nez_bouche, eternuements, yeux_qui_grattent]).

% Sinusite
regle(23, sinusite, [douleur_visage, nez_bouche, mal_de_tete]).
regle(24, sinusite, [douleur_visage, perte_odorat, nez_bouche]).
regle(25, sinusite, [douleur_visage, fievre, mal_de_tete]).

% Bronchite
regle(26, bronchite, [toux_grasse, fatigue, douleurs_musculaires]).
regle(27, bronchite, [toux, fievre, toux_grasse]).
regle(28, bronchite, [toux_grasse, douleur_thoracique, fatigue]).

% Pneumonie
regle(29, pneumonie, [fievre, toux, difficulte_respiratoire]).
regle(30, pneumonie, [toux_grasse, douleur_thoracique, fievre]).
regle(31, pneumonie, [fievre, frissons, difficulte_respiratoire]).

% ==========================================
% MOTEUR D'INFERENCE
% ==========================================

% Une regle est complete si tous ses symptomes sont chez le patient
regle_complete(Id, Maladie) :-
    regle(Id, Maladie, Symptomes),
    forall(member(S, Symptomes), symptome_patient(S)).

% Une maladie est confirmee si TOUTES ses regles sont completes
maladie_confirmee(Maladie) :-
    regle(_, Maladie, _),
    \+ ( regle(Id, Maladie, _),
         \+ regle_complete(Id, Maladie) ).