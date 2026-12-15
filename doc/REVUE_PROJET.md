# Revue du projet PromptoDYS

> Passe de revue complète de l'application Python (dépôt `PromptoDYS_app`), à la recherche de problèmes et d'améliorations possibles.
>
> Date : 12/10/2026. Version revue : 1.2.0, commit `9e62040`. Périmètre : code Python, configuration PyInstaller, dépôt git, documentation, archives de distribution. L'éditeur React (dépôt `promptoDYS_editor`) n'est pas revu ici, seul son bundle compilé dans `build_web/` est examiné.
>
> **Aucune modification de code n'a été faite.** Ce document est un constat et un plan ; chaque correction attend un GO.
>
> **Mise à jour du 15/12/2026** : le statut de chaque constat traité depuis la revue est indiqué sous son titre et dans le [tableau récapitulatif](#11-tableau-récapitulatif). Résolus : C1, C2, B1 à B9, M1 à M9, M12, M13, D1, D2, D3, D5, D6. Partiellement résolus : M11, D4. Reste ouvert : M10. M13 a été ajouté et résolu le 15/12/2026. Les numéros de ligne cités renvoient toujours au commit `9e62040` et ont pu bouger depuis (le code est maintenant dans le paquet `promptodys/`).

---

## Sommaire

1. [Résumé en une page](#1-résumé-en-une-page)
2. [Méthode](#2-méthode)
3. [Constats critiques : sécurité](#3-constats-critiques--sécurité)
4. [Constats importants : bugs fonctionnels](#4-constats-importants--bugs-fonctionnels)
5. [Constats mineurs : qualité du code](#5-constats-mineurs--qualité-du-code)
6. [Dépôt, build et documentation](#6-dépôt-build-et-documentation)
7. [Améliorations possibles](#7-améliorations-possibles)
8. [Ce qui est bien fait](#8-ce-qui-est-bien-fait)
9. [Trois stratégies de remédiation](#9-trois-stratégies-de-remédiation)
10. [Plan d'action proposé](#10-plan-daction-proposé)
11. [Tableau récapitulatif](#11-tableau-récapitulatif)

---

## 1. Résumé en une page

Le projet fonctionne et rend un vrai service. Le cœur du produit (lecture de la note, prompt, streaming Gemini, injection, PDF) est robuste dans le cas nominal et bien documenté. La revue a tout de même relevé **deux problèmes de sécurité à traiter immédiatement**, **sept bugs fonctionnels** dont trois se combinent pour bloquer l'interface, et une série de points de dette technique.

Les cinq priorités, dans l'ordre :

1. **La clé API Gemini a été distribuée en clair** dans les deux archives de distribution (`PromptoDYS_v1.1.zip` et `promptoDYS_v1.2.zip`) et elle est en plus embarquée dans l'exécutable par le fichier spec. Elle doit être révoquée et régénérée. ✅ Fait le 20/10/2026.
2. **Le bouton "Traiter la prise de note" se bloque définitivement** quand le fichier de clé est absent : enchaînement de deux bugs (retour anticipé sans remise à zéro, puis plantage du failsafe sur une option Tkinter invalide). C'est exactement le scénario d'un nouvel utilisateur. ✅ Fait le 28/10/2026.
3. **La fenêtre de contrôle fait 1100 px de haut** avec un minimum à 1000 px : sur un portable d'élève en 1366×768, le bas de la fenêtre (console, bouton Quitter) est hors écran. ✅ Fait le 30/10/2026.
4. **Le code lit `GeminiKey.txt`, `promptodys.prompt` et écrit `reports/` dans le dossier courant**, pas dans le dossier de l'exécutable. Lancé depuis un raccourci, l'application ne trouve plus son prompt. ✅ Fait le 29/10/2026.
5. **Le dépôt transporte des fichiers morts** : trois anciens bundles React (environ 3,5 Mo) qui gonflent l'exécutable, un `requirements.txt` en UTF-16 illisible sur GitHub, et une documentation en partie obsolète (commande d'installation incomplète, menu console disparu). ✅ Fait : bundles morts supprimés et `.map` exclus de l'exe (D1), `requirements.txt` remplacé par uv, documentation corrigée (D3).

---

## 2. Méthode

| Vérification | Outil | Résultat |
|---|---|---|
| Lecture intégrale de [askGeminiPrompto.py](../askGeminiPrompto.py) (1 784 lignes), du spec, du prompt, des docs | Lecture manuelle | Base de tous les constats |
| Analyse statique | `ruff check --select F,E9,B,W6` | 24 signalements, dont 2 vrais bugs (`F821`) |
| Imports inutiles, `except` nus, longueur des fonctions | Script AST maison | 3 imports morts, 4 `except:` nus, une fonction de 559 lignes |
| Option `style=` sur un `tk.Button` | Test Tkinter isolé | `TclError: unknown option "-style"` confirmé |
| Clé API dans l'historique git | `git log --all -- GeminiKey.txt` | Jamais commitée, c'est le bon point |
| Clé API dans les archives de distribution | `unzip -l` sur les deux zips | **Présente en clair dans les deux** |
| Bundles React réellement utilisés | `grep` sur `index.html` et les 4 `main.*.js` | Un seul bundle référencé, trois morts |
| Encodage de `requirements.txt` | `file` | UTF-16 LE avec BOM |

---

## 3. Constats critiques : sécurité

### C1. La clé API Gemini a été distribuée en clair

**Où.** Les deux archives présentes à la racine du projet (ignorées par git, mais ce sont celles qui ont été diffusées) :

- `PromptoDYS_v1.1.zip` contient `GeminiKey.txt` à la racine, avec une clé réelle.
- `promptoDYS_v1.2.zip` contient `dist/GeminiKey.txt`, avec une clé réelle.
- Le dossier `dist/` local contient aussi la clé, et `dist/readme.txt` la présente comme « votre clé API personnelle » alors que c'est celle du développeur.

En plus, [PromptoDYS.spec:13](../PromptoDYS.spec#L13) embarque `GeminiKey.txt` **dans l'exécutable**. N'importe qui peut l'extraire avec un outil comme `pyinstxtractor` en quelques secondes. Ce point est d'ailleurs déjà signalé dans [ARCHITECTURE.md](ARCHITECTURE.md), section 8, mais sans action.

**Pourquoi c'est grave.** Une clé Gemini diffusée peut être utilisée par n'importe qui, à vos frais et sous votre identité Google. Les quotas gratuits peuvent être épuisés et, si la facturation est activée, la note peut monter.

**Pistes.**
1. Révoquer la clé actuelle dans Google AI Studio et en créer une nouvelle. C'est à faire quoi qu'il arrive, et tout de suite.
2. Retirer la ligne `('GeminiKey.txt', '.')` du spec.
3. Ne plus jamais inclure de clé dans une archive : livrer un `GeminiKey.txt` vide ou un `GeminiKey.example.txt`, et laisser l'utilisateur créer le sien (c'est déjà ce que dit `BUILD_v1.2.0_SUCCESS.md`, supprimé depuis, mais l'archive ne le respecte pas).

**Effort.** Faible. Une ligne dans le spec, une régénération de clé, un nettoyage des archives.

**Statut : ✅ résolu.** Le spec n'embarque plus `GeminiKey.txt` (commit `184eb4f`), et ARCHITECTURE.md le rappelle. Les deux archives zip et le dossier `dist/` ne sont plus à la racine du projet. La clé diffusée a été révoquée dans Google AI Studio et remplacée (20/10/2026).

### C2. Les ressources embarquées ne sont jamais lues, et le chemin courant est roi

**Où.** [askGeminiPrompto.py:782](../askGeminiPrompto.py#L782) ouvre `"GeminiKey.txt"`, [askGeminiPrompto.py:816](../askGeminiPrompto.py#L816) ouvre `"promptodys.prompt"`, [askGeminiPrompto.py:728](../askGeminiPrompto.py#L728) crée `"reports"`. Ces trois chemins sont **relatifs au dossier courant** (celui depuis lequel le programme est lancé), pas au dossier de l'exécutable ni au dossier temporaire PyInstaller.

**Conséquences.**
- Le spec embarque `promptodys.prompt` et `GeminiKey.txt` dans l'exe, mais ces copies ne sont jamais lues. Pour la clé, c'est une exposition sans aucun bénéfice (voir C1).
- Lancé depuis un raccourci dont le champ « Démarrer dans » pointe ailleurs, ou depuis une invite de commande dans un autre dossier, l'application répond « Fichier promptodys.prompt introuvable » et crée `reports/` au mauvais endroit.
- En mode développement, `find_web_folder()` cherche `build_web/` depuis `.`, donc le script ne démarre que si on est dans le bon dossier.

**Piste.** Définir une fois pour toutes un `BASE_DIR` : le dossier de `sys.executable` quand on est dans l'exe, celui de `__file__` sinon. Puis construire tous les chemins avec `os.path.join(BASE_DIR, ...)`. Garder `promptodys.prompt` et `build_web/` embarqués via `sys._MEIPASS` comme valeur de secours est possible, mais pas la clé.

**Effort.** Faible à moyen. Une constante et cinq remplacements.

**Statut : ✅ résolu.** Le prompt, renommé `prompto.dys` → `promptodys.prompt`, est lu par `lire_prompto_dys()` dans `sys._MEIPASS` (copie embarquée) quand on tourne dans l'exe, et dans le dossier du script en développement ; un fichier placé à côté de l'exe est ignoré. Pour le reste, une constante `APP_DIR` désigne le dossier de l'application : celui de l'exe une fois packagé (`sys.executable`), celui du script en développement. Le nom `APP_DIR` a été préféré à `BASE_DIR` pour ne pas le confondre avec `sys._MEIPASS`. `GeminiKey.txt` y est lu, `reports/` y est créé (constante `REPORTS_DIR`, utilisée aussi par le bouton « Ouvrir rapports »), et `find_web_folder()` y cherche `build_web/` en développement. Plus rien ne dépend du dossier courant. Le message « GeminiKey.txt introuvable » indique le dossier où la clé est attendue, et le conseil de `LISEZMOI.txt` sur le champ « Démarrer dans » des raccourcis a été retiré.

---

## 4. Constats importants : bugs fonctionnels

### B1. Le failsafe du bouton IA plante sur une option invalide

**Où.** [askGeminiPrompto.py:1403](../askGeminiPrompto.py#L1403) :

```python
btn_ia.configure(text="🤖 Traiter la prise de note", style="Big.TButton", state="normal")
```

`btn_ia` est un `tk.Button` classique (choix de la refonte GUI pour les bordures épaisses). L'option `style=` n'existe que sur les widgets `ttk`. Le test isolé confirme : `TclError: unknown option "-style"`. Le failsafe, censé « débloquer l'interface quoi qu'il arrive », plante donc avant d'avoir réactivé le bouton. L'exception sort dans la console Tkinter, et le bouton reste désactivé.

**Piste.** Supprimer `style="Big.TButton"`. Une ligne.

**Statut : ✅ résolu.** Le failsafe a été supprimé avec la correction de B6 : l'abandon remet désormais le bouton à zéro immédiatement, le failsafe n'avait plus de raison d'être.

### B2. Un échec avant le streaming laisse le bouton en mode « Abandonner »

**Où.** [askGeminiPrompto.py:842](../askGeminiPrompto.py#L842) met `traitement_en_cours = True`, puis les étapes 1 et 3 font `return` ([ligne 857](../askGeminiPrompto.py#L857), [ligne 873](../askGeminiPrompto.py#L873)) **avant** le bloc `try/finally` de l'étape 6, qui est le seul endroit où le bouton et le drapeau sont remis à zéro.

**Scénario concret, celui d'un premier lancement sans clé :**
1. L'utilisateur clique sur « Traiter la prise de note ». Le bouton devient « ⛔ Abandonner le traitement ».
2. `init_gemini_client()` ne trouve pas `GeminiKey.txt`, la fonction sort. Le bouton reste sur « Abandonner », `traitement_en_cours` reste vrai.
3. [Ligne 1437](../askGeminiPrompto.py#L1437) affiche quand même « ✅ Traitement IA terminé ! », puisque `abandon_ia` est faux.
4. L'utilisateur, perplexe, clique sur « Abandonner ». Le bouton passe à « ⏳ Abandon en cours... » et se désactive.
5. Cinq secondes plus tard, le failsafe de B1 plante. **Le bouton est mort jusqu'au redémarrage.**

**Piste.** Encapsuler toute la fonction dans un `try/finally` unique, ou passer par une fonction interne `_traitement()` dont le retour est toujours suivi de la remise à zéro. Et faire remonter un succès/échec pour que le statut affiché soit juste.

**Effort.** Faible. Déplacement d'un `try`.

**Statut : ✅ résolu.** Plutôt qu'élargir le `try`, l'état est rendu à l'appelant. `traitement_gemini()` ne modifie plus `traitement_en_cours`, `abandon_ia` ni le bouton : elle renvoie `True` si le traitement est allé au bout, `False` sinon. `btn_traitement_ia()` lève le drapeau avant de lancer le thread, ce qui ferme aussi une fenêtre où `root.update()` pouvait lancer un second traitement. `run_traitement()` remet le drapeau et le bouton à zéro dans un `finally` et affiche « terminé », « annulé » ou « échec » selon le résultat. La globale `btn_ia_global` a disparu. Le bouton reste désormais sur « Abandonner » jusqu'à la fin de l'injection et du PDF.

### B3. Deux messages d'erreur différés déclenchent un `NameError`

**Où.** [askGeminiPrompto.py:1243](../askGeminiPrompto.py#L1243) et [askGeminiPrompto.py:1442](../askGeminiPrompto.py#L1442), signalés par ruff (`F821 Undefined name 'e'`).

```python
except Exception as e:
    root.after(0, lambda: status_label.config(text=f"❌ Erreur: {str(e)[:30]}"))
```

En Python 3, la variable `e` d'un bloc `except` est **effacée à la sortie du bloc**. La lambda, elle, s'exécute plus tard dans la boucle Tkinter. Au moment où elle tourne, `e` n'existe plus : `NameError`. Résultat : l'erreur d'origine n'est jamais affichée dans la barre de statut, et une deuxième erreur s'ajoute à la première.

**Piste.** Capturer le texte avant : `msg = str(e)[:30]` puis `lambda: status_label.config(text=f"❌ Erreur: {msg}")`.

**Effort.** Trivial.

**Statut : ✅ résolu.** L'occurrence du traitement IA a disparu avec la réécriture de `run_traitement()` pour B6 : l'erreur est loggée et le statut « ❌ Échec du traitement IA (voir les logs) » est affiché par le thread principal. Celle du lancement de l'éditeur, dans `lancer_eel()`, affiche maintenant un message fixe, « ❌ Échec de l'ouverture de l'éditeur (voir les logs) », sans référence à l'exception. Les erreurs des deux tentatives (lancement normal et fallback) restent dans la console.

### B4. La fenêtre de contrôle ne tient pas sur un écran de portable

**Où.** [askGeminiPrompto.py:1472](../askGeminiPrompto.py#L1472) `root.geometry("688x1100")` et [ligne 1478](../askGeminiPrompto.py#L1478) `root.minsize(550, 1000)`.

| Écran | Hauteur utile (barre des tâches déduite) | Verdict |
|---|---|---|
| Portable 1366×768 (très courant chez les élèves) | ~720 px | 380 px de fenêtre hors écran, impossible à réduire |
| 1920×1080 | ~1040 px | Le bouton Quitter et la console sont coupés |
| 2560×1440 | ~1400 px | OK |

Le public cible (collégiens) utilise majoritairement des portables. Les boutons ont des bordures de 12 px, des polices de 16 et des marges de 15 px, ce qui explique la hauteur.

**Piste.** Lire `root.winfo_screenheight()` au démarrage, plafonner la hauteur à 90 % de l'écran, baisser `minsize` à ~650 px, et laisser la console de logs absorber l'espace restant (`expand=True`). Réduire légèrement bordures et paddings sur petit écran.

**Effort.** Faible.

**Statut : ✅ résolu.** La hauteur n'est plus écrite en dur. La fenêtre est cachée pendant sa construction, puis sa hauteur est calculée depuis le contenu (`main_frame.winfo_reqheight()`, bouton Quitter compris), plafonnée à 90 % de la hauteur de l'écran. `minsize` reprend cette hauteur. La largeur minimale est aussi celle du contenu (`main_frame.winfo_reqwidth()`, plus la barre de défilement si elle est nécessaire), au lieu de 550 px : en dessous, le contenu était écrasé, faute de défilement horizontal. La fenêtre s'ouvre à cette largeur : plus aucune dimension n'est écrite en dur. Si l'écran est trop petit, toute la fenêtre défile : `main_frame` est placé dans un `Canvas`, avec une barre verticale qui n'apparaît que si le contenu dépasse. La molette fait défiler la fenêtre, sauf au-dessus de la console, qui garde son propre défilement. La console garde `expand=False`, bordures et polices sont inchangées. Le survol des boutons ne change plus l'épaisseur de leur bordure : `on_button_enter` et `on_button_leave` imposaient 12 px à tous les boutons, y compris « Sauvegarder » et « Ouvrir », créés avec 8 px. Ces deux boutons grandissaient au premier survol, sans jamais revenir à leur taille, et faisaient apparaître la barre de défilement dans une fenêtre ajustée à son contenu. La bordure sombre des boutons n'apparaissait qu'après un survol : `sv_ttk.set_theme()` applique sa palette (`tk_setPalette`) au premier tour de boucle, sur tous les widgets tk, et remplaçait la couleur de bordure et les fonds choisis par le gris clair du thème. Un `root.update()` juste après `set_theme()`, fenêtre encore cachée, applique la palette avant la création des widgets, qui gardent leurs couleurs.

### B5. Port 8080 fixe et relance de l'éditeur fragile

**Où.** [askGeminiPrompto.py:1223](../askGeminiPrompto.py#L1223) `port=8080`, avec en plus `'--app=http://localhost:8080/index.html'` en dur dans les arguments Chrome ([ligne 1225](../askGeminiPrompto.py#L1225)), alors qu'Eel ajoute déjà son propre `--app=`.

- Le port 8080 est l'un des plus utilisés au monde (serveurs de dev, proxys, certaines imprimantes). S'il est pris, `eel.start` échoue, et le fallback utilise... le même port.
- Un échec sur le port laisse des fenêtres ouvertes sur une page d'erreur (constaté le 29/10/2026). `eel.start()` ouvre le navigateur **avant** de démarrer son serveur. Si le port est pris, Chrome affiche la réponse du programme qui occupe le port (un 404 pendant le test), puis le fallback ouvre une seconde fenêtre dans le navigateur par défaut, en 404 elle aussi. L'élève voit le message « ❌ Échec de l'ouverture de l'éditeur » mais reste avec deux fenêtres inutiles à fermer.
- Quand l'utilisateur ferme la fenêtre Chrome, Eel sans `close_callback` appelle `sys.exit()` dans son thread. Le serveur gevent n'est pas arrêté proprement, le port peut rester occupé quelques secondes, et un second clic sur « Ouvrir l'éditeur » peut échouer.
- Le drapeau `editeur_lance` dépend du retour de `eel.start(block=True)`, ce qui est documenté comme « plus fiable que psutil » mais reste indirect.

**Piste.** `port=0` laisse Eel choisir un port libre (et il faut alors retirer le `--app=` manuel). Eel réserve un port libre juste avant d'ouvrir le navigateur, ce qui supprime en pratique l'échec sur un port pris et les fenêtres ouvertes pour rien. Fournir un `close_callback` qui met `editeur_lance` à faux et arrête proprement le serveur.

**Effort.** Faible, mais à tester soigneusement (ouverture, fermeture, réouverture).

**Statut : ✅ résolu.** Le port reste fixe, à 8080 (constante `EEL_PORT`) : `port=0` aurait changé l'origine `http://localhost:<port>` à chaque lancement, et le localStorage et l'IndexedDB de Chrome (thème, brouillon, mode développeur, images) auraient été perdus. Avant d'ouvrir Chrome, `lancer_eel()` vérifie que le port est libre : aucun programme n'y répond, et le serveur peut s'y attacher. S'il est pris, elle réessaie pendant 5 secondes, le temps que le serveur Eel de la session précédente se libère, puis abandonne sans ouvrir de fenêtre. Plus de fenêtres ouvertes sur une page d'erreur. Le `--app=` manuel est gardé, construit depuis `EEL_PORT`, pour rester explicite. Un drapeau `lancement_editeur_en_cours` couvre le temps entre le clic et le signal de React (`on_editor_open`) : la barre de statut affiche « ⏳ Ouverture de l'éditeur en cours, veuillez patienter », un second clic ne lance pas un second éditeur, et « ✅ Éditeur ouvert » n'apparaît qu'au signal de React. Il remplace le message « Éditeur ouvert » affiché d'office au bout de 2 secondes, même quand l'ouverture échouait. Un échec d'ouverture (port pris, ou Chrome qui ne démarre pas) affiche en plus une popup qui dit à l'élève quoi faire, comme les autres situations bloquantes. Trois tests ajoutés dans `tests/test_port.py`. Le `close_callback` n'a pas été ajouté : avec lui, Eel n'appelle plus `sys.exit()` à la fermeture de la fenêtre, et `eel.start(block=True)` ne rend plus la main, donc `lancer_eel()` ne remettrait jamais `editeur_lance` à faux. Il n'est plus nécessaire : `editeur_lance` suit maintenant les signaux d'ouverture et de fermeture envoyés par l'éditeur (B9), et l'attente du port couvre le serveur précédent qui tarde à se libérer. Choix assumés : le `--app=` manuel double celui qu'Eel ajoute, avec la même URL, sans effet ; le fallback en mode `chrome-app`, que Eel 0.18 ne connaît pas, ouvre le navigateur par défaut sans les options Chrome, ce qui sert de secours quand Chrome ne démarre pas.

### B6. Aucun délai maximum sur l'appel Gemini, abandon inopérant si le flux se fige

**Où.** [askGeminiPrompto.py:921](../askGeminiPrompto.py#L921). Le client est créé sans `http_options`, donc sans timeout. Le drapeau `abandon_ia` n'est testé qu'à la réception d'un morceau. Si le réseau tombe en plein streaming sans fermer la connexion, le thread reste bloqué indéfiniment, et le failsafe de 5 s (une fois B1 corrigé) remet le bouton à « Prêt » alors que le thread tourne toujours. Un second clic lancerait un deuxième traitement en parallèle.

**Piste.** `genai.Client(api_key=..., http_options={'timeout': 120_000})` (en millisecondes dans ce SDK), et fermer explicitement l'itérateur de streaming lors d'un abandon (`stream.close()`).

**Effort.** Faible.

**Statut : ✅ résolu, sans timeout.** Le temps de réponse de Gemini est imprévisible, parfois très long, et le `timeout` de `HttpOptions` est en plus transmis au serveur comme délai total (`X-Server-Timeout`) : aucune valeur ne convenait. C'est l'abandon qui a été rendu immédiat. Chaque traitement reçoit son propre jeton d'annulation (`threading.Event`), et la globale `annulation_en_cours` désigne celui du traitement en cours ; elle remplace `abandon_ia` et `traitement_en_cours`. Au clic sur « Abandonner », le jeton est déclenché et l'interface libérée sans attendre le thread, qui ne peut pas être interrompu s'il attend Gemini. Ce thread vérifie son jeton à chaque morceau reçu et à la sortie du flux : s'il se réveille plus tard, il s'arrête avant l'injection dans l'éditeur et le PDF. Sa fin est confiée au thread principal (`root.after`), qui ne touche à l'interface que si ce traitement est toujours celui en cours. Limite connue : si la connexion meurt sans prévenir, le thread abandonné reste bloqué jusqu'à la fermeture de l'application (thread `daemon`, inactif).

### B7. Chrome est lancé avec `--disable-web-security`

**Où.** [askGeminiPrompto.py:1226](../askGeminiPrompto.py#L1226).

Cette option désactive la politique de même origine pour toute la fenêtre. Elle n'est pas nécessaire ici : l'éditeur et Eel sont servis depuis la même origine `localhost`. Si l'éditeur charge un jour une ressource externe (bibliothèque, police, image), cette option supprime la protection du navigateur. Les autres options (`--disable-extensions`, `--no-first-run`) sont raisonnables.

**Piste.** Retirer l'option et vérifier que l'éditeur fonctionne toujours (il devrait).

**Effort.** Trivial, un test à faire.

**Statut : ✅ résolu.** L'option a été retirée (commit `b873d32`), en même temps que l'ajout d'un profil Chrome dédié (`--user-data-dir`). Jusque-là, l'option était en fait ignorée par Chrome, qui ne l'applique qu'avec un profil séparé. Avec le profil dédié, elle devenait active et Chrome affichait le bandeau « flag de ligne de commande non pris en charge ». L'éditeur ne charge que des ressources servies par Eel sur `localhost` et des URL `blob:` et `data:`, qui n'ont pas besoin de cette option.

### B8. Un nom de document vide est accepté, et peut figer l'application

**Où.** [askGeminiPrompto.py:221](../askGeminiPrompto.py#L221), `preparer_chemin_sauvegarde()`. Trouvé en écrivant les tests de R3, le 29/10/2026.

Le nom saisi dans le dialogue « Enregistrer sous » perd son extension, ses caractères interdits et ses espaces. Rien ne vérifie qu'il en reste quelque chose : `"  .md"` donne un nom vide, transmis tel quel à `save_document()`.

- Ailleurs qu'à la racine, le document est sauvegardé sans nom.
- À la racine d'un disque Windows (`C:\  .md`), la boucle anti-récursion ([l. 231](../askGeminiPrompto.py#L231)) ne s'arrête jamais : le dossier `C:\` a lui aussi un nom vide, et le remonter redonne `C:\`. Le thread de la GUI tourne en boucle, l'application se fige. Reproduit en simulant les chemins Windows (`ntpath`).

**Piste.** Refuser un nom vide dans `btn_sauvegarder_document` avec un message clair à l'élève et rouvrir le dialogue, plutôt que de choisir un nom à sa place. Borner la boucle en arrêtant la remontée quand `dirname` ne change plus. Ajouter les deux cas à `tests/test_sauvegarde.py`.

**Effort.** Faible. À traiter dans une branche dédiée.

**Statut : ✅ résolu.** `btn_sauvegarder_document` refuse un nom vide ou qui commence par un point : l'élève voit « Le nom du document est vide ou commence par un point », et le dialogue se rouvre dans le dossier choisi. La boucle anti-récursion de `preparer_chemin_sauvegarde()` s'arrête à la racine du disque, quand `dirname` ne change plus. Un nom qui commence par un point (fichier caché) est refusé : `os.path.splitext` garde `.md` comme nom, selon la convention des fichiers cachés, et sauvegardait dans un dossier `.md`. Ce refus couvre aussi `.` et `..`, qui désignaient le dossier courant ou le parent. L'assainissement retire en plus les points finaux, que Windows supprime des noms de dossier : `abc.` donnait un dossier `abc` et un fichier `abc..md`. Six tests ajoutés à `tests/test_sauvegarde.py`. pytest-timeout (délai de 10 s dans `pyproject.toml`) fait échouer un test qui boucle au lieu de figer pytest.

### B9. L'éditeur ne signale jamais son ouverture à Python

**Où.** [askGeminiPrompto.py:510](../askGeminiPrompto.py#L510), `on_editor_open()` et `on_editor_close()`. Trouvé en corrigeant B5, le 30/10/2026.

Python expose `on_editor_open()` et `on_editor_close()` pour que l'éditeur React signale son ouverture et sa fermeture, et ARCHITECTURE.md décrit ce signal. Mais ni le bundle de `build_web/`, ni les sources de `promptoDYS_editor`, ni son historique git ne les appellent : React expose quatre fonctions à Python et ne l'appelle jamais.

- Ouvrir un document avec le bouton « Ouvrir » quand l'éditeur est fermé lance l'éditeur, puis attend ce signal ([l. 1386](../askGeminiPrompto.py#L1386)) : l'attente dure toujours 30 s et se termine par « ❌ Éditeur non prêt (timeout) », sans charger le document.
- `editeur_lance` n'était levé que par `lancer_eel()`, juste avant d'ouvrir Chrome, et « ✅ Éditeur ouvert » s'affichait au bout de 2 s quoi qu'il arrive.

**Statut : ✅ résolu.** Dans `promptoDYS_editor` (`src/hooks/useEelBridge.js`), un effet appelle `eel.on_editor_open()` au montage de l'éditeur, après l'exposition des fonctions à Python, et `eel.on_editor_close()` à la fermeture de la page (`beforeunload`, au mieux : la connexion peut se fermer avant l'envoi). Le bundle de `build_web/` a été recompilé avec cette modification. Côté Python, « ✅ Éditeur ouvert » et `editeur_lance` ne dépendent plus que de ce signal (voir B5).

---

## 5. Constats mineurs : qualité du code

### M1. Imports et dépendances inutilisés

- `import markdown` ([ligne 33](../askGeminiPrompto.py#L33)), `PageBreak` ([ligne 44](../askGeminiPrompto.py#L44)), `TableOfContents` ([ligne 45](../askGeminiPrompto.py#L45)) : jamais utilisés. Le spec déclare aussi `'markdown'` en `hiddenimports`.
- `psutil` est dans `requirements.txt` mais plus dans le code (l'ancienne détection par processus a été retirée).
- La docstring d'en-tête parle de `PromptoDYS.py` et de `build/index.html`, qui n'existent pas.

**Statut : ✅ résolu.** Les trois imports morts ont été retirés, ainsi que la dépendance `markdown` (`pyproject.toml`, `uv.lock`, `hiddenimports` du spec). `psutil` a disparu avec `requirements.txt` (voir D2). La docstring d'en-tête ne cite plus `PromptoDYS.py`, mais mentionnait toujours `build/index.html` (le dossier est `build_web/`) et une « Interface console » qui n'existe plus. Elle a été réécrite quand `askGeminiPrompto.py` est devenu une simple enveloppe de `promptodys.app.main()` (R5, étape 3) : elle ne décrit plus que le point d'entrée et la façon de lancer l'application.

### M2. Code mort

- `menu_console()`, `lire_contenu()`, `ecrire_contenu()` ([lignes 1059 à 1143](../askGeminiPrompto.py#L1059-L1143)) : l'ancien menu console, jamais appelé depuis la refonte GUI, mais toujours documenté dans le README.
- `historique_llm` et `ajouter_message_llm()` : rempli à chaque traitement, jamais lu.
- `web_folder_global` : déclaré global, utilisé uniquement dans `main()`.

**Statut : ✅ résolu.** Le menu console (`menu_console()`, `lire_contenu()`, `ecrire_contenu()`) a été supprimé (commit `793fe44`), et le README ne le décrit plus. `historique_llm` et `ajouter_message_llm()` ont été supprimés, ainsi que l'étape 11 « Historique de session » du traitement IA, qui en compte désormais dix. `web_folder_global` est devenue une variable locale de `main()`.

### M3. Signalements ruff automatiquement corrigeables

Quatre `except:` nus (lignes 64, 104, 110, 117) qui attrapent aussi `KeyboardInterrupt` et `SystemExit`. Vingt f-strings sans variable (`f"..."` sans accolades), sans effet mais qui brouillent la lecture. `ruff check --fix` règle l'ensemble.

**Statut : ✅ résolu.** Les f-strings vides avaient été corrigées avec `ruff --fix`. Les `except:` nus deviennent `contextlib.suppress(Exception)` dans `RedirectText` et `except (ImportError, AttributeError, OSError)` pour le réglage DPI : Ctrl+C et `sys.exit()` ne sont plus avalés. Deux docstrings (`save_document`, `load_document`) portent un `# noqa: W293` plutôt que d'être modifiées. `ruff check` ne signale plus rien.

### M4. Un fichier de 1 784 lignes, une fonction de 559 lignes, douze variables globales

`gui_control_panel()` contient six fonctions imbriquées, la construction de l'interface, la redirection de stdout et la boucle principale. `traitement_gemini()` fait 221 lignes. L'état est partagé par des `global` (`editeur_lance`, `abandon_ia`, `traitement_en_cours`, `btn_ia_global`, `root_global`, `status_label_global`, `streaming_text_global`, `current_document_path`, `last_editor_activity`, `logs_complets`, `historique_llm`, `web_folder_global`).

Ce n'est pas un bug, mais c'est ce qui a rendu B1 et B2 possibles : l'état du bouton est modifié depuis quatre endroits différents. Le découpage naturel, qui suit déjà les commentaires de section du fichier :

| Module proposé | Contenu | Lignes actuelles |
|---|---|---|
| `config.py` | `BASE_DIR`, `__version__`, modèle, port, chemins | éparpillé |
| `gemini_client.py` | `init_gemini_client`, `lire_prompto_dys`, `extraire_*`, `traitement_gemini` | 772 à 1054 |
| `rapport_pdf.py` | `preparer_contenu_rapport_complet`, `convertir_markdown_vers_paragraphes`, `generer_pdf_reportlab`, `sauvegarder_rapport` | 458 à 750 |
| `documents.py` | `save_document`, `load_document`, `_get_documents_folder` | 191 à 410 |
| `bridge_eel.py` | `get_markdown`, `set_markdown`, `on_editor_open/close`, `find_web_folder` | 132 à 455 |
| `gui.py` | `gui_control_panel` et ses boutons, `RedirectText` | 1146 à 1752 |
| `askGeminiPrompto.py` | `main()` seulement | 1755 à 1784 |

**Statut : ✅ résolu, par couches plutôt que par le tableau ci-dessus** (R5 de [RECOMMANDATIONS.md](RECOMMANDATIONS.md)). Le code est dans le paquet `promptodys/` : `domain/` (règles et cas d'usage), `infrastructure/` (Gemini, Eel, disque, PDF, configuration), `presentation/` (panneau Tkinter) et le module d'assemblage `app.py` (`main()`, traitement IA). `askGeminiPrompto.py` n'est plus qu'une enveloppe de 15 lignes. `gui_control_panel()` est devenue la classe `ControlPanel`, dont les gestionnaires de boutons sont des méthodes. Les `global` ont disparu : l'état de l'éditeur et du traitement est porté par des attributs du panneau, et `logs_complets` est devenue `report_logs` dans `app.py`. `traitement_gemini()` est réparti entre `process_note()` (domaine, étapes 3 à 8) et `run_processing()` (assemblage, étapes 1, 2 et 9). Avec R6, l'état de l'éditeur est regroupé dans `EditorState` (`presentation/editor_state.py`), et l'attente active du signal de React est remplacée par `Event.wait`.

### M5. Les dix premiers caractères de la clé API sont écrits dans les logs et archivés dans le PDF

[Ligne 777](../askGeminiPrompto.py#L777). Ces logs sont copiés dans la section 3 du rapport PDF. Les six premiers caractères sont communs à toutes les clés Google, donc la fuite réelle est de quatre caractères. Faible, mais sans utilité : un simple « Clé API chargée (39 caractères) » suffit.

**Statut : ✅ résolu.** La portion loggée a été raccourcie : le log n'affiche plus que les 4 derniers caractères de la clé (`Clé API chargée (...xxxx)`) au lieu des 10 premiers, ce qui suffit à identifier la clé utilisée sans exposer de partie exploitable. Le log se trouve désormais dans `gemini_model.create_client()`. Il est gardé volontairement : quand on jongle avec plusieurs clés, il permet de savoir laquelle a servi pour un traitement (les premiers caractères, communs à toutes les clés Google, ne le permettraient pas).

### M6. Nom de fichier image non assaini à la sauvegarde

[Ligne 289](../askGeminiPrompto.py#L289) : `os.path.join(images_dir, image["filename"])` utilise tel quel un nom venant du JavaScript. Un nom contenant `..\` écrirait hors du dossier `images/`. Le risque réel est faible (tout est local), mais `os.path.basename()` règle la question en un mot.

**Statut : ✅ résolu.** `DiskDocumentStore.save()`, déplacé dans `promptodys/infrastructure/disk_document_store.py`, ne garde que le dernier composant du nom (`os.path.basename`) : `../../x.png` est écrit en `images/x.png`. Un nom vide, `.` ou `..` est ignoré avec un message, le document est quand même enregistré. Deux tests dans `tests/infrastructure/test_disk_document_store.py`.

### M7. Double avertissement « Balises NOTE absentes »

`extraire_contenu_note()` ([ligne 819](../askGeminiPrompto.py#L819)) et `traitement_gemini()` ([ligne 992](../askGeminiPrompto.py#L992)) testent tous deux la présence des balises et loggent le même message. Un seul test suffirait.

**Statut : ✅ résolu.** Depuis l'extraction du domaine (R5), seule `note.extract_note_content()` signale l'absence des balises ; le cas d'usage `processing.process_note()` ne la teste plus et le dit en commentaire.

### M8. Le parseur Markdown du PDF a des trous prévisibles

- Les émojis sont retirés par une **liste fixe** ([ligne 591](../askGeminiPrompto.py#L591)). Tout émoji absent de la liste devient un carré noir avec Helvetica. Le prompt lui-même impose « 😉 » dans la section Avertissement, et il n'est pas dans la liste : **chaque rapport PDF contient un carré noir** dans la note corrigée. Les icônes des logs (🖼️, 🟢, ⛔, 🚫, 📌, 📡) non plus. (R7 a ajouté ✂️, l'émoji de l'étape 6, à la liste : le problème de fond reste.)
- L'italique en ligne est détecté par `\*([^*]+)\*` ([ligne 661](../askGeminiPrompto.py#L661)), ce qui abîme les formules du type `$a*b*c$` et les multiplications dans les notes de maths.
- Les listes numérotées (`1)`, `1.`) ne sont pas reconnues et sortent en texte brut.

**Piste.** Remplacer la liste d'émojis par une plage Unicode (`[\U0001F300-\U0001FAFF☀-➿]`), ou mieux, enregistrer une police Unicode dans ReportLab. Le projet embarque déjà `OpenDyslexic-Regular.otf` et `Lexend` dans `build_web/fonts/` : les utiliser dans le PDF rendrait les rapports eux-mêmes lisibles par le public DYS (voir A1).

**Statut : ✅ résolu**, dans le parseur actuel (`promptodys/infrastructure/pdf_report.py`), sans attendre R8 ni A1 :
- les émojis sont retirés par plages Unicode (`_EMOJI_PATTERN`), avec les caractères invisibles qui les assemblent (sélecteur de variante U+FE0F, liaison U+200D…). Les flèches et les symboles mathématiques, que ReportLab prend dans la police Symbol, restent. Une police de texte n'aurait pas suffi : aucune n'a d'émojis, et ReportLab dessine un carré noir pour un caractère manquant ;
- l'italique et le gras suivent la règle de Markdown pour les espaces (`2 * 3 * 4` garde ses étoiles), et ne sont pas appliqués au milieu d'un mot (`a*b*c`, `$x*y*z$`, `2**3` gardent leurs étoiles). L'italique ne commence pas après `)` ni ne finit avant `(` (`(x+1)*(x+2)*(x+3)` garde ses étoiles). Même règle dans l'éditeur ;
- les listes numérotées (`1.`, `1)`) sont reconnues, avec le même retrait que les puces.

Deux autres trous, trouvés en corrigeant, sont réglés aussi :
- le gras et l'italique n'étaient appliqués ni dans les puces, ni dans les titres : les métadonnées de chaque rapport affichaient `**Input tokens :**` ;
- la note d'origine, les logs et le flux de l'IA, indentés de quatre espaces, étaient relus comme du Markdown : un `# ` de la note devenait un titre. Ils sont désormais dans des blocs `~~~` (`report._verbatim()`), rendus tels quels dans un seul cadre.

### M9. La console de logs Tkinter grossit sans limite

`update_streaming_text()` insère sans jamais purger. Chaque morceau de streaming ajoute une ligne. Sur une session d'une après-midi avec plusieurs traitements, le widget `Text` accumule des centaines de kilo-octets et ralentit. Une purge au-delà de 2 000 lignes règle le problème en trois lignes.

**Statut : ✅ résolu** avec R7. La console reçoit les logs par une file relevée toutes les 100 ms et supprime les lignes les plus anciennes au-delà de 2 000 (`CONSOLE_MAX_LINES` dans `promptodys/presentation/control_panel.py`). Les morceaux du flux ne font plus une ligne chacun : ils s'écrivent à la suite (`log_marks.FRAGMENT`).

### M10. `root.after()` appelé depuis des threads secondaires

C'est le mécanisme utilisé partout pour revenir sur le thread Tkinter. Il fonctionne en pratique sur CPython Windows, mais il n'est pas garanti thread-safe par Tk. Le symptôme classique est un `RuntimeError: main thread is not in main loop` à la fermeture. Le remplacement par une `queue.Queue` lue par un `root.after(100, poll)` est l'approche documentée. À faire seulement si le symptôme apparaît.

### M11. Fermeture par `os._exit(0)`

[Ligne 1183](../askGeminiPrompto.py#L1183). La fenêtre Chrome reste ouverte après la fermeture du panneau, et rien n'est flushé proprement. Un `eel`-side `close` ou un `close_callback` (voir B5) permettrait une sortie plus nette.

**Statut : 🟡 partiellement résolu.** Fermer le panneau avec l'éditeur ouvert demande confirmation, puis ferme l'éditeur : Python appelle `closeEditor()`, exposée par React (`window.close()`, qui déclenche la sauvegarde locale et `on_editor_close()`), attend la confirmation au plus 3 s, puis quitte. Sous Windows, Chrome s'arrête avec sa dernière fenêtre ; sur Mac il reste lancé sans fenêtre, sans conséquence. Reste `os._exit(0)`, conservé.

### M12. Effets de bord à l'import

[Lignes 207 à 209](../askGeminiPrompto.py#L207-L209) créent `Documents\PromptoDYS` et impriment, au moment où le module est importé. Cela empêche d'importer le fichier dans un test sans toucher au disque. À déplacer dans `main()`.

**Mise à jour du 20/10/2026.** Le commit `b873d32` ajoute un second effet de bord du même type : `CHROME_PROFILE_DIR = _get_chrome_profile_dir()` crée le dossier du profil Chrome dédié à l'import. À déplacer dans `main()` avec le premier.

**Statut : ✅ résolu.** Au niveau du module, `PROMPTO_DOCS_DIR` et `CHROME_PROFILE_DIR` ne font plus que calculer un chemin. `main()` crée les deux dossiers à côté de `reports/` et les annonce avec `log_message`. L'appel Windows `SetProcessDpiAwareness`, qui modifiait un réglage de tout le processus dès l'import, est lui aussi déplacé au début de `main()`, toujours avant la création de la fenêtre Tk. Le test `tests/test_import.py` vérifie que l'import ne crée aucun dossier PromptoDYS.

### M13. Le nettoyage des marqueurs `__BOLD_n__` soigne un bug de l'éditeur

*Ajouté le 15/12/2026, en corrigeant le constat E2 de l'éditeur.*

`note.replace_bold_markers()` remplace chaque `__BOLD_n__` par un séparateur `---`, à l'extraction de la réponse de Gemini (`extract_note_content()`) et dans le PDF (`pdf_report.clean_html_tags()`). Ces marqueurs venaient de `cleanIsolatedAsterisks`, dans l'éditeur : pour supprimer les `*` isolées, elle mettait le gras et l'italique de côté sous des marqueurs, mais un gras à l'intérieur d'un italique n'était pas restauré. `*voir **page 3** ici*` devenait `*voir __BOLD_0__ ici*` dans l'éditeur, puis dans la note d'origine envoyée à Gemini, qui le recopiait.

Le nettoyage Python ne récupère rien : le texte en gras est déjà perdu, et un `---` le remplace au milieu de la phrase.

**Piste.** La source est corrigée dans l'éditeur (branche `fix/math-asterisks` de `promptoDYS_editor`, constat E2 de `doc/REVUE_EDITEUR.md`) : `cleanIsolatedAsterisks` est remplacée par `cleanBlankLines`, qui ne crée plus de marqueurs. Une fois ce bundle copié dans `build_web/`, retirer `replace_bold_markers()`, ses deux appels, ses deux tests (`tests/domain/test_note.py`, `tests/infrastructure/test_pdf_report.py`) et le paragraphe « Nettoyage des marqueurs `__BOLD_n__` » de `doc/WORKFLOW_GEMINI.md`.

**Statut : ✅ résolu.** Le nouveau bundle est dans `build_web/`. `replace_bold_markers()`, ses deux appels et ses tests sont retirés, ainsi que le paragraphe de `doc/WORKFLOW_GEMINI.md`.

---

## 6. Dépôt, build et documentation

### D1. Trois anciens bundles React traînent dans `build_web/`

`index.html` et `asset-manifest.json` référencent `main.63c59ca4.js`. Les fichiers `main.6fd5b08d.js`, `main.e1572bd0.js`, `main.ea163566.js` et leurs `.map` et `.LICENSE.txt` sont des restes de copies précédentes (le commit `811c1b1` en a ajouté deux d'un coup).

| Effet | Détail |
|---|---|
| Exécutable gonflé | Le spec inclut tout `build_web/static/`, donc environ 3,5 Mo de JS mort plus environ 5 Mo de source maps partent dans l'exe. |
| Démarrage ralenti | `eel.init()` ouvre et scanne chaque `.js` du dossier pour y trouver les `expose()`. |
| Confusion | Deux des vieux bundles n'exposent pas `readDocumentData`. En cas de régression d'`index.html`, le diagnostic serait pénible. |

**Piste.** Dans la procédure de copie (section 6 d'ARCHITECTURE.md), vider `build_web/static/` avant de copier. Exclure les `.map` du spec, ils ne servent qu'au débogage dans le navigateur.

**Statut : ✅ résolu.** Les trois vieux bundles et leurs fichiers associés ont été supprimés lors de la recompilation de l'éditeur pour B9 : `build_web/static/` a été vidé avant la copie du nouveau build, et la procédure d'ARCHITECTURE.md le demande désormais. Le spec embarque `build_web/static/` sans les `.map` (liste `STATIC_DATAS`) : l'exe perd environ 0,8 Mo, et 3,65 Mo de moins sont extraits à chaque lancement. Les `.map` restent dans `build_web/` pour déboguer l'éditeur en développement, et les `.LICENSE.txt` du bundle restent embarqués. Le `sourceMappingURL` des bundles et `asset-manifest.json` citent toujours les `.map` : seules les DevTools, si on les ouvre dans l'exe, affichent un 404.

### D2. `requirements.txt` est en UTF-16

**Statut : ✅ résolu.** `requirements.txt` a été supprimé au profit de uv : dépendances directes dans `pyproject.toml`, versions figées avec hashes dans `uv.lock`.

Signature d'un `pip freeze > requirements.txt` sous PowerShell 5. `pip` le lit grâce au BOM, mais GitHub l'affiche en caractères chinois, `git diff` le traite en binaire, et tout outil tiers (Dependabot, un `cat`) échoue. Le fichier est aussi un gel complet avec 40 dépendances transitives, ce qui masque les cinq vraies : `eel`, `google-genai`, `reportlab`, `sv-ttk`, et `pyinstaller` pour le build.

**Piste.** `pip freeze | Out-File -Encoding utf8 requirements.txt`, ou mieux un `requirements.txt` court à la main et un `requirements-lock.txt` gelé.

### D3. Documentation en partie obsolète ou contradictoire

| Fichier | Problème | Statut |
|---|---|---|
| [README.md](../README.md) | La commande `pip install eel google-genai reportlab markdown` **oublie `sv_ttk`** : un nouveau contributeur obtient `ModuleNotFoundError` au premier lancement. Même oubli dans `README_ANTIVIRUS.md` et `BUILD_STATUS.md`. | ✅ Résolu : installation par `uv sync --locked` dans README.md et README_ANTIVIRUS.md |
| README.md | Décrit un « menu console avec 3 options » qui n'existe plus, une structure avec `/REPORTS` et `data/` (le code écrit `reports/`, `data/` n'est utilisé nulle part), « 848 lignes » (il y en a 1 784), « Python 3.8+ » alors que le build se fait en 3.13. | ✅ Résolu : menu console, nombre de lignes et version de Python corrigés, `data/` retiré de la structure |
| [CONTRIBUTING.md](../CONTRIBUTING.md) | Parle de la branche `main`, le dépôt utilise `master`. Le remote `upstream` pointe sur `ORIGINAL_OWNER/PromptoDYS`, un reste de gabarit. | ✅ Résolu : `master`, clone du fork et `upstream` vers `lecinquiemejour-code/PromptoDYS_app` (l'éditeur, lui, garde `main`) |
| `BUILD_STATUS.md` | Décrivait un problème Python 3.10.0 résolu depuis, et contredisait `BUILD_v1.2.0_SUCCESS.md`. | ✅ Supprimé |
| `BUILD_v1.2.0_SUCCESS.md` | Compte rendu du build local de la v1.2.0 (janvier 2026) : Python 3.13, taille et hash d'un exe qui n'est plus distribué, `prompto.dys` personnalisable, métadonnées Windows annoncées mais désactivées dans le spec, cases « à tester » jamais cochées. Le build passe désormais par la CI. | ✅ Supprimé (historique dans CHANGELOG.md et git) |
| [README_ANTIVIRUS.md](../README_ANTIVIRUS.md) | Lien VirusTotal « [À ajouter après build] » depuis janvier. | ✅ Résolu : le hash SHA256 de chaque version est calculé par le workflow de release et écrit dans les notes de la Release ; le README y renvoie (au lieu du hash de la 1.2.0) et explique la vérification sur VirusTotal |
| `.env.template` | Le nom suggère un fichier `.env`, c'est en fait le gabarit de `GeminiKey.txt`. `GeminiKey.example.txt` serait plus clair. | ✅ Résolu : renommé en [GeminiKey.txt.template](../GeminiKey.txt.template), visible même avec les extensions masquées dans Windows, et livré avec la notice [LISEZMOI.txt](../LISEZMOI.txt) |
| [CHANGELOG.md](../CHANGELOG.md) 1.2.0 | Annonce « Métadonnées Windows complètes », mais la ligne `version='version_info.txt'` est **commentée** dans le spec. L'exe n'a donc pas de métadonnées, ce qui aggrave les faux positifs antivirus que le même changelog prétend réduire. | ✅ Résolu : le spec construit les métadonnées sous Windows à partir de la version de `pyproject.toml` (table de textes en français), `version_info.txt` est supprimé |
| [promptodys.prompt](../promptodys.prompt) | Accolade `}` orpheline ligne 28 (le bloc `{` ouvert ligne 2 est déjà fermé ligne 6), « faire » pour « faite », « a colorer », « meme ». Gemini s'en accommode, mais c'est le cerveau pédagogique du produit. | ✅ Résolu : accolade orpheline et « faite » corrigés (commit `564d873`), puis « à colorer » et « même » |

### D4. Le numéro de version est dupliqué à quatre endroits

`__version__` dans le code, le badge du README, `version_info.txt` et le CHANGELOG. Rien ne les relie. Le `__version__` du code n'est d'ailleurs lu nulle part (il pourrait au moins apparaître dans le titre de la fenêtre et dans le pied du rapport PDF, qui affiche en dur « Gemini 3.8 Flash »).

**Statut : 🟡 partiellement résolu.** Le pied du rapport PDF affiche maintenant la constante `GEMINI_MODEL` au lieu d'un nom de modèle en dur. La constante `__version__`, jamais lue, a été supprimée. La version de référence est celle de `pyproject.toml`, que le workflow de release compare au tag. Les métadonnées Windows de l'exe sont construites par le spec à partir de cette version (`version_info.txt` supprimé, voir D3). Restent dupliqués à la main : le badge du README et le CHANGELOG.

### D5. Fichiers volumineux dans le dépôt et à sa racine

- Le PDF « Procédure complète - Création d'un exécutable PyInstaller » (946 Ko) est versionné. Il doublonne ARCHITECTURE.md section 6 et les deux fichiers BUILD_*.
- Deux archives de 39 et 45 Mo et un `build backup 290825.zip` vivent à la racine du projet (ignorés par git, mais synchronisés par Dropbox). Leur place est dans une release GitHub.

**Statut : ✅ résolu.** Les archives zip ne sont plus à la racine du projet, et les livrables sont désormais publiés en Release GitHub par le workflow [release-windows.yml](../.github/workflows/release-windows.yml). Le PDF de procédure, entièrement obsolète (`prompt.md`, `pip`, ancien `find_web_folder`), est supprimé : la procédure à jour est dans ARCHITECTURE.md §6 et CONTRIBUTING.md.

### D6. Aucun test automatisé

Déjà noté dans les docs. Ce qui rend la chose facile à démarrer : plusieurs fonctions sont **pures** (pas d'interface, pas de réseau) et testables en dix lignes chacune :

- `extraire_contenu_note()`, `extraire_debrief_correction()` : avec et sans balises, avec marqueurs `__BOLD_n__`.
- `nettoyer_html_tags()` et `convertir_markdown_vers_paragraphes()` : titres, listes, bloc de code, émojis, `<span>`.
- `lire_prompto_dys()` : fichier sans `[TEXTE]`.
- La logique anti-récursion de `btn_sauvegarder_document` (à extraire dans une fonction).

Dix tests `pytest` suffiraient à protéger le cœur contre les régressions, notamment pendant le découpage M4.

**Statut : ✅ résolu.** pytest est installé (groupe `dev`, `uv run pytest`). `tests/test_import.py` protège la correction de M12 ; `test_note.py`, `test_rapport.py` et `test_sauvegarde.py` couvrent les fonctions pures (R3 de [RECOMMANDATIONS.md](RECOMMANDATIONS.md)). `nettoyer_html_tags()` a été sortie de `convertir_markdown_vers_paragraphes()` et l'anti-récursion extraite dans `preparer_chemin_sauvegarde()`. `convertir_markdown_vers_paragraphes()` (qui produit des objets reportlab) reste sans test : elle sera remplacée par R8. `lire_prompto_dys()` lit un fichier sur le disque : hors du périmètre des fonctions pures, elle n'est pas testée non plus.

---

## 7. Améliorations possibles

Ce sont des propositions, pas des défauts. Elles ne sont pas demandées et restent à valider une par une (règle YAGNI).

| Réf. | Proposition | Intérêt | Effort |
|---|---|---|---|
| A1 | Rapport PDF en police OpenDyslexic ou Lexend (déjà dans `build_web/fonts/`) | Les rapports deviennent lisibles par le public cible, et M8 disparaît | Faible |
| A2 | Lire la clé dans la variable d'environnement `GEMINI_API_KEY` en priorité, fichier en secours | Plus de clé sur disque pour qui le souhaite, compatible avec la pratique courante | Faible |
| A3 | Regrouper modèle, `thinking_budget`, température, port, dimensions de fenêtre en constantes de tête de fichier (ou dans `config.yaml` qui existe déjà) | Changer de modèle sans chercher dans 1 784 lignes | Faible. 🟡 En partie fait : `GEMINI_MODEL` et `GEMINI_THINKING_LEVEL` sont des constantes (commit `3339731`) ; port et dimensions de fenêtre restent en dur |
| A4 | Nommer le rapport PDF d'après le document courant (`rapport_MonCours_20261012_1530.pdf`) | Retrouver un rapport parmi cinquante | Faible |
| A5 | Journal sur disque via le module `logging` (fichier `promptodys.log` avec rotation) | Diagnostiquer un problème chez un utilisateur sans lui demander de copier la console | Faible. ✅ Fait avec R7 : `logs/promptodys.log`, à côté de l'exécutable, 1 Mo × 3, DEBUG compris |
| A6 | Afficher le coût estimé d'un traitement à partir des tokens | Sensibiliser à la consommation | Faible |
| A7 | Proposer la sauvegarde avant de fermer si l'éditeur est ouvert, au lieu du seul avertissement | Moins de notes perdues | Moyen |
| A8 | Tester la clé API au démarrage (un appel `count_tokens` léger) et afficher un message clair | Évite le scénario B2 et guide le premier lancement | Faible |

---

## 8. Ce qui est bien fait

Il est utile de le dire, pour ne pas y toucher pendant la remédiation.

- **La clé n'a jamais été commitée.** Le `.gitignore` et le `.gitattributes` sont complets et en place depuis le premier commit.
- **Le traitement IA est lisible** : onze étapes numérotées, logs explicites, deux accumulateurs distincts (réponse seule, flux complet), extraction tolérante aux balises manquantes.
- **Le streaming avec abandon** est la bonne architecture, et le `finally` de l'étape 6 est au bon endroit pour le cas nominal.
- **La sauvegarde « façon Arduino »** (dossier = nom du document, images à côté) est simple, explicable à un élève, et compatible avec l'éditeur seul.
- **L'attente du vrai signal React** (`on_editor_open`) avant de charger un document, avec timeout, est plus fiable que l'ancienne détection par processus.
- **La documentation technique** (ARCHITECTURE.md, WORKFLOW_GEMINI.md) est à jour, précise et honnête sur les points faibles. Peu de projets de cette taille l'ont.
- **Le bouton Ouvrir lance l'éditeur si besoin**, le dialogue de sauvegarde se souvient du dernier dossier, et la protection anti-récursion `equations/equations/` montre que les cas réels ont été rencontrés et traités.

---

## 9. Trois stratégies de remédiation

### Option 1 : corrections ciblées, fichier inchangé

Corriger C1, C2, B1 à B7, M1, M3, M5 à M7, D1 à D3 dans le fichier actuel, sans le découper.

- **Avantages.** Chaque correction fait une à dix lignes. Faible risque, revue facile, livrable en une session. Aucun impact sur la procédure de build.
- **Inconvénients.** Le fichier reste à 1 784 lignes avec ses douze globales ; le prochain bug de même nature que B1/B2 reste probable. Pas de tests.
- **Quand la choisir.** Si l'objectif est une version 1.2.1 rapide et sûre pour les utilisateurs actuels.

### Option 2 : corrections ciblées, puis découpage en modules avec tests

Option 1, puis M4 (six modules) et D6 (dix tests sur les fonctions pures), en deux lots distincts et deux commits.

- **Avantages.** Les tests écrits avant le découpage garantissent qu'il ne casse rien. Le découpage rend l'état du bouton local à `gui.py` et supprime la majorité des `global`. Conforme aux règles de travail du projet (un fichier par responsabilité, KISS).
- **Inconvénients.** Deux à trois sessions. Le spec PyInstaller doit être vérifié (les modules locaux sont détectés automatiquement, mais il faut rebuilder et retester l'exe). Les docs ARCHITECTURE.md et WORKFLOW_GEMINI.md doivent être mises à jour pour les nouveaux noms de fichiers.
- **Quand la choisir.** Si le projet doit continuer à évoluer (export DOCX, interface professeurs, prévus dans le CHANGELOG).

### Option 3 : refonte autour d'une classe d'application

Remplacer les globales par une classe `PromptoApp` qui porte l'état (éditeur, traitement, document courant) et expose les actions des boutons comme méthodes ; le reste comme l'option 2.

- **Avantages.** État unique, testable, plus de `global`. C'est la structure « propre » d'une application Tkinter.
- **Inconvénients.** Réécriture de la quasi-totalité du fichier. Risque de régression élevé sans tests d'interface, qui n'existent pas et sont coûteux à écrire. Rupture avec le style procédural que les docs et le CONTRIBUTING décrivent. Contraire au principe de simplicité pour un projet maintenu par une personne.
- **Quand la choisir.** Pas maintenant.

**Recommandation : l'option 2.** L'option 1 d'abord, parce que les quatre premiers constats ne peuvent pas attendre. Puis le découpage, parce que le CHANGELOG annonce des évolutions et que la structure actuelle rendra chacune plus risquée. L'option 3 n'apporte pas assez pour son coût.

---

## 10. Plan d'action proposé

Chaque lot est un commit. Chaque étape attend un GO et s'accompagne d'une mise à jour de la todo list.

### Lot 0 : sécurité, hors code (à faire aujourd'hui)

1. Révoquer la clé Gemini actuelle dans Google AI Studio et en générer une nouvelle. Mettre à jour `GeminiKey.txt` local. ✅ Fait (20/10/2026).
2. ✅ Fait : `dist/` et les deux archives zip ne sont plus à la racine du projet. ~~Supprimer `dist/GeminiKey.txt`, et retirer la clé des deux archives zip (ou supprimer les archives).~~

### Lot 1 : corrections ciblées (une session)

| # | Fichier | Action | Constat |
|---|---|---|---|
| 1 | `PromptoDYS.spec` | ✅ Fait : `('GeminiKey.txt', '.')` retiré, métadonnées Windows construites depuis `pyproject.toml`, `.map` exclus | C1, D3 |
| 2 | `askGeminiPrompto.py` | Introduire `BASE_DIR`, l'utiliser pour clé, prompt, `reports/`, `build_web/` | C2 |
| 3 | `askGeminiPrompto.py` | Supprimer `style="Big.TButton"` ligne 1403 | B1 |
| 4 | `askGeminiPrompto.py` | Englober `traitement_gemini()` dans un `try/finally` unique, retourner un booléen, corriger le statut ligne 1437 | B2 |
| 5 | `askGeminiPrompto.py` | ✅ Fait : plus de référence à `e` dans les lambdas (message fixe renvoyant aux logs) | B3 |
| 6 | `askGeminiPrompto.py` | ✅ Fait : taille calculée depuis le contenu (hauteur plafonnée à 90 % de l'écran), défilement vertical | B4 |
| 7 | `askGeminiPrompto.py` | ✅ Fait : `--disable-web-security` retiré ; port 8080 gardé (stockage de Chrome) mais vérifié avant d'ouvrir Chrome, popup si l'ouverture échoue, état de l'éditeur suivi par les signaux de React | B5, B7 |
| 8 | `askGeminiPrompto.py` | `http_options` avec timeout, fermeture du stream à l'abandon | B6 |
| 9 | `askGeminiPrompto.py` | 🟡 En partie fait : imports morts, `menu_console` et compagnie, `historique_llm` retirés. `ruff` est propre (M3). Restent : `basename` sur le nom d'image ; log de clé sans extrait (depuis : `basename` fait avec M6, log de clé gardé volontairement, voir M5) | M1, M2, M3, M5, M6, M7 |
| 10 | `build_web/static/` | ✅ Fait : trois vieux bundles supprimés, `.map` exclus par le spec | D1 |
| 11 | `requirements.txt` | ✅ Fait : remplacé par `pyproject.toml` + `uv.lock` | D2 |
| 12 | `README.md`, `CONTRIBUTING.md`, `BUILD_STATUS.md`, `GeminiKey.txt.template`, `promptodys.prompt` | ✅ Fait : corrections listées en D3, voir la colonne Statut | D3 |
| 13 | Build | `pyinstaller --clean`, test sur machine sans clé, avec clé, depuis un raccourci | Validation |

### Lot 2 : tests sur les fonctions pures (une demi-session)

14. Créer `tests/test_extraction.py` et `tests/test_pdf_markdown.py`, dix tests `pytest`, sans réseau ni interface.

### Lot 3 : découpage en modules (une à deux sessions)

15. Déplacer les blocs selon le tableau de M4, un module par commit, en relançant les tests à chaque étape.
16. Mettre à jour ARCHITECTURE.md et WORKFLOW_GEMINI.md (noms de fichiers, section 7).
17. Rebuild et test de l'exe.

### Lot 4 : améliorations (à la demande)

18. A1 (police DYS dans le PDF) et A8 (test de clé au démarrage) sont les deux qui apportent le plus pour le moins d'effort.

---

## 11. Tableau récapitulatif

| Réf. | Gravité | Constat | Effort | Lot |
|---|---|---|---|---|
| C1 | ✅ Résolu | Clé API distribuée dans les zips et embarquée dans l'exe (plus embarquée, zips retirés, clé révoquée) | Faible | 0, 1 |
| C2 | ✅ Résolu | Chemins relatifs au dossier courant ; ressources embarquées jamais lues (`APP_DIR`, prompt embarqué) | Faible | 1 |
| B1 | ✅ Résolu | Failsafe du bouton plante (`style=` sur `tk.Button`) (failsafe supprimé) | Trivial | 1 |
| B2 | ✅ Résolu | Retour anticipé sans reset : bouton bloqué, faux statut « terminé » (état rendu à l'appelant) | Faible | 1 |
| B3 | ✅ Résolu | `NameError` dans deux messages d'erreur différés (messages fixes renvoyant aux logs) | Trivial | 1 |
| B4 | ✅ Résolu | Fenêtre de 1100 px hors écran sur portable (taille calculée depuis le contenu, défilement si l'écran est trop petit) | Faible | 1 |
| B5 | ✅ Résolu | Port 8080 fixe, relance fragile, `--app` dupliqué (port vérifié avant d'ouvrir Chrome, popup en cas d'échec, état suivi par les signaux de React) | Faible | 1 |
| B6 | ✅ Résolu | Pas de timeout Gemini, abandon inopérant si flux figé (abandon immédiat, sans timeout) | Faible | 1 |
| B7 | ✅ Résolu | `--disable-web-security` inutile (retiré) | Trivial | 1 |
| B8 | ✅ Résolu | Nom de document vide accepté, boucle infinie à la racine d'un disque (nom vide refusé, boucle bornée) | Faible | 1 |
| B9 | ✅ Résolu | L'éditeur ne signalait jamais son ouverture : « Ouvrir » avec l'éditeur fermé échouait après 30 s (signal ajouté dans l'éditeur React) | Faible | 1 |
| M1 | ✅ Résolu | Imports et dépendances inutilisés (retirés ; docstring d'en-tête réécrite) | Trivial | 1 |
| M2 | ✅ Résolu | Code mort (menu console, historique, `web_folder_global`) | Trivial | 1 |
| M3 | ✅ Résolu | `except:` nus, f-strings vides (`except` ciblés, `ruff check` propre) | Trivial | 1 |
| M4 | ✅ Résolu | Fichier monolithique, douze globales (paquet en trois couches, plus de `global`) | Moyen | 3 |
| M5 | ✅ Résolu | Extrait de clé dans les logs et le PDF (raccourci aux 4 derniers caractères, gardé volontairement pour savoir quelle clé a servi) | Trivial | 1 |
| M6 | ✅ Résolu | Nom d'image non assaini (`basename`, nom inutilisable ignoré) | Trivial | 1 |
| M7 | ✅ Résolu | Double avertissement NOTE (un seul signalement, dans `extract_note_content()`) | Trivial | 1 |
| M8 | ✅ Résolu | Parseur PDF : émojis (carré noir garanti), italique vs maths, listes numérotées (émojis retirés par plages Unicode, italique et gras sans étoile au milieu d'un mot, listes numérotées reconnues ; gras dans les puces et blocs bruts `~~~` en plus) | Faible | 1 ou 4 |
| M9 | ✅ Résolu | Console Tk sans purge (purge au-delà de 2 000 lignes) | Trivial | 1 |
| M10 | 🟡 Mineur | `root.after` depuis threads | Faible | si symptôme |
| M11 | 🟡 Partiellement résolu | `os._exit`, Chrome reste ouvert (l'éditeur est fermé avec le panneau ; `os._exit` conservé) | Faible | 1 |
| M12 | ✅ Résolu | Effets de bord à l'import (un second ajouté : dossier du profil Chrome) (dossiers et réglage DPI déplacés dans `main()`) | Trivial | 2 |
| M13 | ✅ Résolu | Nettoyage `__BOLD_n__` qui soigne un bug de l'éditeur (source corrigée dans l'éditeur, nettoyage Python retiré) | Trivial | après `build_web/` |
| D1 | ✅ Résolu | Trois bundles React morts, `.map` dans l'exe (bundles supprimés, `.map` exclus par le spec) | Trivial | 1 |
| D2 | ✅ Résolu | `requirements.txt` en UTF-16 (remplacé par uv) | Trivial | 1 |
| D3 | ✅ Résolu | Docs obsolètes, `sv_ttk` absent de la commande d'installation, `version=` commenté (installation, README, CONTRIBUTING, README_ANTIVIRUS et prompt corrigés ; métadonnées Windows construites par le spec) | Faible | 1 |
| D4 | 🟡 Partiellement résolu | Version dupliquée quatre fois (modèle du pied PDF via `GEMINI_MODEL`, métadonnées de l'exe tirées de `pyproject.toml` ; badge du README et CHANGELOG toujours à la main) | Faible | 3 |
| D5 | ✅ Résolu | Archives et PDF lourds dans le dépôt ou à la racine (archives retirées, PDF obsolète supprimé) | Trivial | 1 |
| D6 | ✅ Résolu | Aucun test (pytest installé, tests de l'import et des fonctions pures) | Faible | 2 |
