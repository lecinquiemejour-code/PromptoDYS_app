# Couche infrastructure

Adaptateurs des ports et accès au monde extérieur : `eel_editor.py`, `gemini_model.py`, `disk_document_store.py`, `pdf_report.py`, `config.py`, `logs.py`.

## Règles

- Un adaptateur hérite explicitement du port qu'il implémente (`class EelEditor(ports.Editor)`) ; pyright vérifie la conformité.
- N'importe jamais `promptodys.presentation` (contrat import-linter) et ne touche jamais l'interface. Les signaux de React (ouverture, fermeture de l'éditeur) passent par les fonctions enregistrées avec `eel_editor.set_event_handlers()`.
- Les fonctions JavaScript que Python appelle par Eel (`readMarkdown`...) doivent être synchrones côté React : Eel n'attend pas une promesse, une fonction `async` arrive comme `{}`. Voir [doc/ARCHITECTURE.md](../../doc/ARCHITECTURE.md), section 3.
- Chemins (dans [config.py](config.py)) : `GeminiKey.txt`, `reports/` et `logs/` sont résolus depuis `APP_DIR` (dossier de l'exe, ou racine du dépôt en dev) ; le prompt `promptodys.prompt` et `build_web/` depuis la copie embarquée (`sys._MEIPASS`) dans l'exe ; les documents de l'élève dans `Documents/PromptoDYS` ; le profil Chrome dédié hors de Documents (`%LOCALAPPDATA%`, `~/Library/Application Support`), pour qu'OneDrive ne le synchronise pas.
- Une erreur de Gemini montre à l'élève un message clair (503 surcharge, 429 quota, dans `gemini_model.py`) et garde l'erreur brute en DEBUG.

## Choix assumés : ne pas les reproposer sans demande

- **Modèle Gemini** : `GEMINI_MODEL = "gemini-3.8-flash"` et `GEMINI_THINKING_LEVEL = LOW`, validés après tests ([doc/WORKFLOW_GEMINI.md](../../doc/WORKFLOW_GEMINI.md)). `MEDIUM` coûte 2 000 à 3 000 jetons de plus pour un gain de forme seulement ; Flash-Lite interprète mal l'écriture phonétique DYS. La qualité s'améliore par le prompt (`promptodys.prompt`), pas par le modèle.
- **Prompt embarqué** : pas de prompt personnalisable à côté de l'exe ; changer le prompt demande un rebuild.
- **Log de la clé API** : « Clé API chargée (...xxxx) » (4 derniers caractères) est gardé, pour savoir quelle clé a servi.
- **Note complète en DEBUG** : `eel_editor` logge en entier la note lue et la note injectée ; le fichier `logs/promptodys.log` sert au dépannage. Ne pas tronquer.
